"""Document-grounded Q&A over ALL of a user's uploaded documents.

Every factual statement in an answer comes from the uploaded text itself and is shown with a
verbatim quote and the file name. The assistant may add its own plain-language sentence around the
found fact (template engine offline, or an LLM chain Gemini -> Groq when keys are set) but never invents values:
if the documents do not state something, it says so.

Pipeline: chunk documents -> fuzzy document focus (so "flat of Bandara" finds the "Bandra" deed) ->
question intent (start date, rent, deposit ...) -> rule-based extraction from the best passages ->
sentence composed in en/hi/mr. General legal questions additionally get the legal knowledge base.
"""
import json
import math
import re
from datetime import date, timedelta

from rapidfuzz import fuzz, process
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from . import clauses as C
from . import llm as llm_chain
from . import rag
from .translator import _MON_L

MONTHS_EN = "January February March April May June July August September October November December".split()
UNIT_L = {"en": {"day": "day", "week": "week", "month": "month", "year": "year"},
          "hi": {"day": "दिन", "week": "सप्ताह", "month": "माह", "year": "वर्ष"},
          "mr": {"day": "दिवस", "week": "आठवडे", "month": "महिने", "year": "वर्षे"}}

STOP = set("""a an the of in on at for to is was are were be been what which who whom whose when where why how much many does do did
can could should would will shall tell me about give show please this that these those it its with from by and or if any there
agreement deed document documents pdf file files flat property house plot date dates starting start started begin begins
beginning commence commencement end ends ending expiry expire rent monthly deposit amount price notice period term duration
details detail information info stated mentioned written clause tenant landlord seller buyer owner party parties""".split())

# ---------------------------------------------------------------- chunking

SENT_SPLIT = re.compile(r"(?<=[.;।])\s+|\n+")


ABBR = re.compile(r"\b(Rs|No|Nos|Mr|Mrs|Ms|Smt|Shri|Dr|Sr|Sq|Ft|St|Rd|Ltd|Pvt|Dt|S\.?No|Sy|Cts|approx|etc|w\.e\.f|e\.g|i\.e)\.", re.I)


ABBR_DEV = re.compile(r"(?<![\u0900-\u097Fa-zA-Z])(रु|रू|क्र|नं|सौ|श्री|श्रीमती|कु|चौ|डॉ|सं|ता|प्र)\.")


def sentences(text: str):
    t = ABBR.sub(lambda m: m.group(0)[:-1] + "\u2024", text)
    t = ABBR_DEV.sub(lambda m: m.group(0)[:-1] + "\u2024", t)  # protect abbreviation dots from the splitter
    return [x.strip().replace("\u2024", ".") for x in SENT_SPLIT.split(t) if len(x.strip()) > 8]


def _pages(doc):
    text = doc["text"] or ""
    pages = text.split("\f")
    numbered = len(pages) > 1 or doc["filename"].lower().endswith(".pdf")
    return pages, numbered


def make_chunks(docs):
    """Passages with page number and paragraph id (page text is separated by form-feed characters at upload)."""
    out = []
    for d in docs:
        pages, numbered = _pages(d)
        for pi, ptxt in enumerate(pages):
            page = pi + 1 if numbered else None
            if pi == 0 and ptxt.strip():
                out.append({"doc": d, "text": ptxt.strip()[:700], "kind": "head", "page": page, "para": 1})  # preamble: date, place, parties
            try:
                parts = [c if isinstance(c, str) else c.get("text", "") for c in C.segment_clauses(ptxt)]
            except Exception:
                parts = [ptxt[i:i + 600] for i in range(0, len(ptxt), 500)]
            for n, c in enumerate(parts, 1):
                out.append({"doc": d, "text": c, "kind": "clause", "page": page, "para": n})
    return [c for c in out if c["text"].strip()]


def locate(doc, quote):
    """(page, paragraph id) of a quoted sentence inside a document, or (None, None)."""
    key = re.sub(r"\s+", " ", quote)[:50]
    pages, numbered = _pages(doc)
    for pi, ptxt in enumerate(pages):
        flat = re.sub(r"\s+", " ", ptxt)
        if key and key in flat:
            paras = [x for x in re.split(r"\n\s*\n|\n(?=\d+\.\s)", ptxt) if x.strip()]
            for n, para in enumerate(paras, 1):
                if key in re.sub(r"\s+", " ", para):
                    return (pi + 1 if numbered else None), n
            return (pi + 1 if numbered else None), None
    return None, None


# ------------------------------------------------------------ doc focus (fuzzy)

WORD = re.compile(r"[A-Za-z0-9]{3,}|[ऀ-ॿ]{3,}")


def _vocab(doc):
    if "_vocab" not in doc:
        doc["_vocab"] = sorted({w.lower() for w in WORD.findall((doc["text"] or "") + " " + doc["filename"])})
    return doc["_vocab"]


PLACES = {"बांद्रा": "bandra", "वांद्रे": "bandra", "पुणे": "pune", "मुंबई": "mumbai", "ठाणे": "thane", "नाशिक": "nashik", "नागपूर": "nagpur",
          "नागपुर": "nagpur", "हडपसर": "hadapsar", "कल्याण": "kalyan", "अंधेरी": "andheri", "दादर": "dadar", "औरंगाबाद": "aurangabad",
          "कोल्हापूर": "kolhapur", "सातारा": "satara", "नवी मुंबई": "navi mumbai", "पिंपरी": "pimpri", "चिंचवड": "chinchwad"}


def focus_docs(question, docs):
    """Return (focus docs, unmatched terms, unmatched capitalised names). Handles a place/person only some documents contain."""
    bridged = question + " " + " ".join(en for dv, en in PLACES.items() if dv in question)
    proper = {w.lower() for i, w in enumerate(re.findall(r"[A-Za-z]{4,}", question)) if w[0].isupper() and question.find(w) > 0}
    toks = [t.lower() for t in WORD.findall(bridged) if t.lower() not in STOP and len(t) >= 4]
    toks = [t for t in toks if re.match(r"[a-z0-9]", t)]  # Devanagari words in an English document cannot be matched by spelling
    if not toks:
        return docs, [], []
    present = {}
    for t in toks:
        hit = []
        for d in docs:
            m = process.extractOne(t, _vocab(d), scorer=fuzz.ratio, score_cutoff=82)
            if m:
                hit.append(d["id"])
        present[t] = set(hit)
    unmatched = [t for t, h in present.items() if not h]
    n = len(docs)
    scores = {d["id"]: 0.0 for d in docs}
    for t, h in present.items():
        if not h or n == 1:
            continue
        w = math.log((n + 1) / (len(h) + 0.5))
        for i in h:
            scores[i] += w
    best = max(scores.values()) if scores else 0
    hard = [t for t in unmatched if t in proper]
    if best <= 0.3:
        return docs, unmatched, hard
    return [d for d in docs if scores[d["id"]] >= 0.5 * best], unmatched, hard


# ----------------------------------------------------------------- retrieval

def _script(t):
    dev = len(re.findall(r"[\u0900-\u097F]", t))
    return "dev" if dev > 0.3 * max(1, len(re.findall(r"[A-Za-z\u0900-\u097F]", t))) else "lat"


def rank_chunks(question, chunks, k=5, min_score=0.2):
    """Hybrid ranking like a vector-search system: lexical (char + word TF-IDF) + keyword overlap
    + multilingual semantic embeddings when available + a small language boost. Scores are in 0..1."""
    if not chunks:
        return []
    texts = [c["text"].lower() for c in chunks]
    q = question.lower()
    lex = [0.0] * len(chunks)
    for vec, w in ((TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True), 1.0),
                   (TfidfVectorizer(token_pattern=r"[\w\u0900-\u097F]+", ngram_range=(1, 2), sublinear_tf=True, stop_words="english"), 0.5)):
        try:
            m = vec.fit_transform(texts + [q])
        except ValueError:
            continue
        sc = cosine_similarity(m[-1], m[:-1])[0]
        lex = [a + w * b for a, b in zip(lex, sc)]
    lex = [x / 1.5 for x in lex]
    toks = [t for t in WORD.findall(q) if t not in STOP]
    wsets = [set(WORD.findall(tx)) for tx in texts]
    kw = [(sum(1 for t in toks if t in ws) / len(toks)) if toks else 0.0 for ws in wsets]
    lexical = [0.75 * a + 0.25 * b for a, b in zip(lex, kw)]
    sem = None
    try:
        from . import embed
        if embed.available():
            vecs = embed.encode([c["text"] for c in chunks] + [question])
            sem = (vecs[:-1] @ vecs[-1]).tolist()
    except Exception:
        sem = None
    qs = _script(question)
    final = []
    for i, c in enumerate(chunks):
        boost = 0.05 if _script(c["text"]) == qs else 0.0
        base = 0.4 * lexical[i] + 0.55 * max(0.0, sem[i]) if sem is not None else 0.95 * lexical[i]
        final.append(min(1.0, base + boost * (1 if base > 0.05 else 0)))
    order = sorted(range(len(chunks)), key=lambda i: -final[i])
    return [(final[i], chunks[i]) for i in order[:k] if final[i] >= min_score]


# ------------------------------------------------------------------- intents

INTENTS = [  # priority order
    ("floor", r"\b(floor|storey|story)\b|मजल|मंज़िल|मंजिल"),
    ("end_date", r"\b(end\w*|expir\w*|valid\s+(?:till|until)|till\s+when|until\s+when|last\s+date)\b|समाप्त|खत्म|संपत|मुदत\s*संपण"),
    ("start_date", r"\b(start\w*|begin\w*|commenc\w*|effective|executed|made\s+on|dated|signed|signing|date)\b|शुरू|प्रारंभ|सुरू|सुरुवात|आरंभ|तारीख|तारिख|दिनांक"),
    ("deposit", r"\b(deposit|advance|earnest)\b|डिपॉज़िट|डिपॉझिट|अनामत|जमानत|अग्रिम"),
    ("rent", r"\b(rent|licen[cs]e\s+fee)\b|किराया|भाडे|भाडं"),
    ("price", r"\b(price|consideration|sale\s+amount|sold\s+for|cost|purchase)\b|कीमत|मूल्य|किंमत|प्रतिफल"),
    ("notice", r"\bnotice\b|नोटिस|नोटीस"),
    ("penalty", r"\b(penalty|late\s+fee|interest|fine|default)\b|जुर्माना|दंड|ब्याज|व्याज"),
    ("term", r"\b(duration|term|tenure|how\s+long|period)\b|अवधि|कालावधी|मुदत"),
    ("area", r"\b(area|size|sq|square|carpet|built.?up)\b|क्षेत्रफ|चौरस|वर्ग"),
    ("survey", r"\b(survey|gat|cts|khasra|property\s+id)\b|सर्वे|सर्व्हे|गट"),
    ("parties", r"\b(who|parties|landlord|tenant|lessor|lessee|seller|vendor|buyer|purchaser|owner|principal|attorney|agent|name)\b|कौन|कोण|मालक|मालिक|विक्रे|खरीद|खरेदी|किरायेदार|भाडेकरू"),
    ("registration", r"\b(registered|registration|stamp)\b|पंजीकरण|नोंदणी|स्टांप|स्टॅम्प|मुद्रांक"),
]
INTENT_RES = [(n, re.compile(r, re.I)) for n, r in INTENTS]
LEGAL_Q = re.compile(r"\b(law|legal|legally|act|section|rights?|allowed|valid|enforceable|mandatory|compulsory|required|need|needs|register|registered|registration|stamp\s+duty|illegal|court)\b|कानून|क़ानून|कायदा|कायदे", re.I)


def detect_intent(q):
    for name, rx in INTENT_RES:
        if rx.search(q):
            return name
    return None


# ---------------------------------------------------------------- formatting

def fmt_date(iso, lang):
    y, m, d = (int(x) for x in iso.split("-"))
    mon = MONTHS_EN[m - 1] if lang == "en" else _MON_L[lang][m - 1]
    return f"{d} {mon} {y}"


def fmt_dur(du, lang):
    n, u = du["value"], du["unit"]
    u = {"days": "day", "weeks": "week", "months": "month", "years": "year"}.get(u, u)
    if u not in UNIT_L["en"]:
        return du["raw"]
    w = UNIT_L[lang][u]
    if lang == "en" and n != 1:
        w += "s"
    return f"{n} {w}"


def fmt_amt(a, lang):
    v = a["value"]
    whole, _, frac = (f"{v:.2f}" if not float(v).is_integer() else str(int(v))).partition(".")
    head, tail = whole[:-3], whole[-3:]  # Indian digit grouping: 3,30,000
    s = (re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head) + "," if head else "") + tail + ("." + frac if frac else "")
    return ("Rs. " if lang == "en" else "₹") + s


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    y += d.year
    m += 1
    for day in (d.day, 30, 29, 28):
        try:
            return date(y, m, day)
        except ValueError:
            continue


def end_from(start_iso, du):
    s = date.fromisoformat(start_iso)
    n, u = du["value"], {"days": "day", "weeks": "week", "months": "month", "years": "year"}.get(du["unit"], du["unit"])
    if u == "day":
        return (s + timedelta(days=n) - timedelta(days=1)).isoformat()
    if u == "week":
        return (s + timedelta(weeks=n) - timedelta(days=1)).isoformat()
    months = n * (12 if u == "year" else 1)
    return (add_months(s, months) - timedelta(days=1)).isoformat()


# ----------------------------------------------------------------- extractors

K_COMM = re.compile(r"commenc|begin|start|effective|w\.?e\.?f|with effect|शुरू|प्रारंभ|सुरू|आरंभ|प्रभावी", re.I)
K_MADE = re.compile(r"made|executed|dated|entered|signed|day of|बनाया|केला|निष्पादित|दिनांक|तारीख|तारिख|रोजी|को", re.I)
K_END = re.compile(r"expir|end(?:s|ing)?\s+on|until|till|up\s*to|valid\s+(?:till|until)|समाप्त|तक|पर्यंत|संपेल|संपुष्टात", re.I)
K_TERM = re.compile(r"period\s+of|term\s+of|for\s+a\s+(?:term|period)|tenure|duration|अवधि|कालावधी|मुदत|के\s+लिए|साठी", re.I)
K_TERM_NO = re.compile(r"notice|lock-?in|deposit|interest|late|penalt|refund|नोटिस|नोटीस|डिपॉ", re.I)
KW = {
    "rent": re.compile(r"rent|licen[cs]e\s+fee|किराया|भाडे|भाडं", re.I),
    "deposit": re.compile(r"deposit|advance|डिपॉज़िट|डिपॉझिट|अनामत|जमानत|अग्रिम", re.I),
    "price": re.compile(r"consideration|sale\s+(?:price|amount)|price|sum\s+of|total|प्रतिफल|कीमत|मूल्य|किंमत|रक्कम|राशि", re.I),
    "notice": re.compile(r"notice|नोटिस|नोटीस", re.I),
    "penalty": re.compile(r"penalt|late|interest|default|fine|जुर्माना|दंड|ब्याज|व्याज|विलंब|उशीर", re.I),
}
ROLE_Q = {"landlord": ("Landlord", "Lessor"), "lessor": ("Lessor", "Landlord"), "tenant": ("Tenant", "Lessee"), "lessee": ("Lessee", "Tenant"),
          "seller": ("Vendor", "Seller"), "vendor": ("Vendor", "Seller"), "buyer": ("Purchaser", "Buyer"), "purchaser": ("Purchaser", "Buyer"),
          "principal": ("Principal",), "attorney": ("Agent", "Attorney"), "agent": ("Agent", "Attorney")}


def _dates_in(s):
    return C.extract_entities(s)["dates"]


def x_start(doc, q):
    sents = sentences(doc["text"])
    best = None
    for i, s in enumerate(sents):
        ds = _dates_in(s)
        if not ds:
            continue
        if K_COMM.search(s):
            w, kind = 3, "commence"
        elif K_MADE.search(s) and i < 8:
            w, kind = 2, "executed"
        else:
            continue
        if not best or w > best[0]:
            best = (w, kind, ds[0]["iso"], s)
    if not best:
        return None
    return {"kind": best[1], "iso": best[2], "evidence": [best[3]]}


def x_term(doc, q):
    for s in sentences(doc["text"]):
        if K_TERM.search(s) and not K_TERM_NO.search(s):
            d = C.extract_entities(s)["durations"]
            if d:
                return {"dur": d[0], "evidence": [s]}
    return None


def x_end(doc, q):
    for s in sentences(doc["text"]):
        if K_END.search(s) and not K_TERM_NO.search(s):
            ds = _dates_in(s)
            if ds:
                return {"kind": "explicit", "iso": ds[0]["iso"], "evidence": [s]}
    st, tm = x_start(doc, q), x_term(doc, q)
    if st and tm:
        try:
            return {"kind": "calc", "iso": end_from(st["iso"], tm["dur"]), "start": st["iso"], "dur": tm["dur"],
                    "evidence": st["evidence"] + tm["evidence"]}
        except Exception:
            return None
    return None


def _money(doc, key, q, want_dur=False):
    for s in sentences(doc["text"]):
        if KW[key].search(s):
            e = C.extract_entities(s)
            if e["amounts"] or (want_dur and e["durations"]) or e["percentages"]:
                return {"amounts": e["amounts"], "durations": e["durations"], "pcts": e["percentages"], "evidence": [s]}
    return None


def x_rent(doc, q): return _money(doc, "rent", q)
def x_deposit(doc, q): return _money(doc, "deposit", q, True)
def x_price(doc, q): return _money(doc, "price", q)
def x_penalty(doc, q): return _money(doc, "penalty", q, True)


def x_notice(doc, q):
    for s in sentences(doc["text"]):
        if KW["notice"].search(s):
            d = C.extract_entities(s)["durations"]
            if d:
                return {"durations": d, "evidence": [s]}
    return None


def _head_evidence(doc, pat):
    for s in sentences(doc["text"]):
        if re.search(pat, s, re.I):
            return [s]
    return [sentences(doc["text"])[0]] if sentences(doc["text"]) else []


def x_area(doc, q):
    a = C.extract_entities(doc["text"])["areas"]
    return {"areas": a, "evidence": _head_evidence(doc, r"sq|square|क्षेत्र|चौरस|वर्ग|area")} if a else None


def x_survey(doc, q):
    e = C.extract_entities(doc["text"])
    v = e["survey_numbers"] + e["property_ids"]
    return {"ids": v, "evidence": _head_evidence(doc, r"survey|सर्वे|सर्व्हे|property\s+id|cts|gat")} if v else None


def x_parties(doc, q):
    p = C.extract_entities(doc["text"])["parties"]
    if not p:
        return None
    ql = q.lower()
    want = {r for k, roles in ROLE_Q.items() if re.search(rf"\b{k}\b", ql) for r in roles}
    sel = [x for x in p if x["role"] in want] if want else p
    if not sel:
        return None
    return {"parties": sel, "evidence": _head_evidence(doc, re.escape(sel[0]["name"].split()[0]))}


def x_registration(doc, q):
    e = C.extract_entities(doc["text"])
    return {"reg": e["has_registration"], "stamp": e["has_stamp_paper"],
            "evidence": _head_evidence(doc, r"regist|stamp|पंजीकर|नोंदणी|स्टांप|स्टॅम्प|मुद्रांक")}


ORD = {"ground": ("ground", "भूतल", "तळमजला"), "first": ("first", "पहली", "पहिल्या"), "second": ("second", "दूसरी", "दुसऱ्या"),
       "third": ("third", "तीसरी", "तिसऱ्या"), "fourth": ("fourth", "चौथी", "चौथ्या"), "fifth": ("fifth", "पाँचवीं", "पाचव्या"),
       "sixth": ("sixth", "छठी", "सहाव्या"), "seventh": ("seventh", "सातवीं", "सातव्या"), "eighth": ("eighth", "आठवीं", "आठव्या"),
       "ninth": ("ninth", "नौवीं", "नवव्या"), "tenth": ("tenth", "दसवीं", "दहाव्या")}
NUMORD = {"1st": "first", "2nd": "second", "3rd": "third", "4th": "fourth", "5th": "fifth", "6th": "sixth", "7th": "seventh", "8th": "eighth",
          "9th": "ninth", "10th": "tenth"}


def x_floor(doc, q):
    m = re.search(r"(?:flat|unit|apartment|shop|office)\s*(?:no\.?|number|#)?\s*([A-Za-z]?\d+[A-Za-z]?)", q, re.I) or re.search(r"\b(\d{2,4})\b", q)
    num = m.group(1) if m else None
    for s_ in sentences(doc["text"]):
        if not re.search(r"floor|storey|मजल|मंज़िल|मंजिल", s_, re.I) or (num and not re.search(rf"\b{re.escape(num)}\b", s_)):
            continue
        fm = re.search(r"\b(ground|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|1st|2nd|3rd|[4-9]th|10th)\s+floor", s_, re.I)
        if not fm:
            continue
        ordw = NUMORD.get(fm.group(1).lower(), fm.group(1).lower())
        bm = re.search(r"[“\"']([^”\"']{3,40})[”\"']", s_)
        tm = re.search(r"(\d+|[A-Za-z]+)[\s-]*(?:storey(?:ed)?|story|floors?)\b(?!\s+(?:of|on))", s_, re.I)
        total = None
        for ss in sentences(doc["text"]):
            tm2 = re.search(r"(?:building|tower|wing)[^.]{0,60}?(\d+|[a-z]+)[\s-]*(?:storey(?:ed)?|story|floors)\b|(\d+)\s+floors", ss, re.I)
            if tm2:
                total = (tm2.group(1) or tm2.group(2))
                break
        return {"num": num, "ord": ordw if ordw in ORD else None, "raw": fm.group(0), "building": bm.group(1) if bm else None, "total": total, "evidence": [s_]}
    return None


EXTRACT = {"floor": x_floor, "start_date": x_start, "end_date": x_end, "term": x_term, "rent": x_rent, "deposit": x_deposit, "price": x_price,
           "notice": x_notice, "penalty": x_penalty, "area": x_area, "survey": x_survey, "parties": x_parties,
           "registration": x_registration}

# ------------------------------------------------------------------ sentences
# keys: s(tart commence / executed), e(xplicit / calc) ... written per language

T = {
    "en": {
        "commence": "According to {doc}, the agreement starts (commences) on {v}.",
        "executed": "In {doc}, the agreement is made/dated {v}. The document does not state a separate start date, so this is the date it was made.",
        "explicit": "According to {doc}, the agreement ends on {v}.",
        "calc": "{doc} does not state an end date directly. It starts on {s} and runs for {d}, so it works out to end on about {v}.",
        "term": "{doc} states the period of the agreement as {v}.",
        "rent": "In {doc}, the rent is stated as {v}.",
        "deposit": "In {doc}, the deposit is stated as {v}.",
        "price": "In {doc}, the price / consideration is stated as {v}.",
        "notice": "In {doc}, the notice period mentioned is {v}.",
        "penalty": "In {doc}, the late / penalty charge mentioned is {v}.",
        "area": "In {doc}, the property area is stated as {v}.",
        "survey": "In {doc}, the survey / property number is {v}.",
        "parties": "In {doc}, the persons named are: {v}.",
        "reg_yes": "{doc} mentions registration.", "reg_no": "{doc} does not clearly mention registration.",
        "stamp_yes": "It also refers to stamp paper / stamp duty.", "stamp_no": "It does not clearly refer to stamp paper / stamp duty.",
        "none": "I searched {n} of your uploaded document(s) but could not find this stated, so I will not guess.",
        "pass": "Closest passages from your documents:",
        "unmatched": "I could not find “{t}” in your documents, so I looked through all of them.",
        "nodocs": "You have not uploaded any documents yet, so I can only answer from the legal knowledge base.",
        "legal": "Legal background (general information, not advice):", "quote": "From the document", "source": "Document",
        "note": "Answers quote your own documents. Check the original before relying on them. Not legal advice.",
        "and": " and ", "per_month": "per month"},
    "hi": {
        "commence": "{doc} के अनुसार, यह समझौता {v} से शुरू होता है।",
        "executed": "{doc} में समझौता {v} को बनाया/दिनांकित है। दस्तावेज़ में अलग से शुरुआत की तारीख नहीं दी गई है, इसलिए यही बनने की तारीख है।",
        "explicit": "{doc} के अनुसार, यह समझौता {v} को समाप्त होता है।",
        "calc": "{doc} में समाप्ति की तारीख सीधे नहीं दी गई है। यह {s} से शुरू होकर {d} चलता है, इसलिए लगभग {v} को समाप्त होगा।",
        "term": "{doc} में समझौते की अवधि {v} बताई गई है।",
        "rent": "{doc} में किराया {v} बताया गया है।",
        "deposit": "{doc} में डिपॉज़िट {v} बताया गया है।",
        "price": "{doc} में कीमत / प्रतिफल {v} बताया गया है।",
        "notice": "{doc} में नोटिस अवधि {v} बताई गई है।",
        "penalty": "{doc} में देरी / जुर्माने का शुल्क {v} बताया गया है।",
        "area": "{doc} में संपत्ति का क्षेत्रफल {v} बताया गया है।",
        "survey": "{doc} में सर्वे / संपत्ति क्रमांक {v} है।",
        "parties": "{doc} में ये व्यक्ति नामित हैं: {v}।",
        "reg_yes": "{doc} में पंजीकरण का उल्लेख है।", "reg_no": "{doc} में पंजीकरण का स्पष्ट उल्लेख नहीं है।",
        "stamp_yes": "इसमें स्टांप पेपर / स्टांप शुल्क का भी उल्लेख है।", "stamp_no": "इसमें स्टांप पेपर / शुल्क का स्पष्ट उल्लेख नहीं है।",
        "none": "मैंने आपके {n} दस्तावेज़ों में खोजा, लेकिन यह लिखा नहीं मिला, इसलिए मैं अनुमान नहीं लगाऊँगा।",
        "pass": "आपके दस्तावेज़ों के सबसे नज़दीकी अंश:",
        "unmatched": "आपके दस्तावेज़ों में “{t}” नहीं मिला, इसलिए मैंने सभी में खोजा।",
        "nodocs": "आपने अभी कोई दस्तावेज़ अपलोड नहीं किया है, इसलिए मैं केवल क़ानूनी ज्ञान-आधार से उत्तर दे सकता हूँ।",
        "legal": "क़ानूनी पृष्ठभूमि (सामान्य जानकारी, सलाह नहीं):", "quote": "दस्तावेज़ से", "source": "दस्तावेज़",
        "note": "उत्तर आपके अपने दस्तावेज़ों से उद्धृत हैं। भरोसा करने से पहले मूल देखें। यह क़ानूनी सलाह नहीं है।",
        "and": " और ", "per_month": "प्रति माह"},
    "mr": {
        "commence": "{doc} नुसार, हा करार {v} पासून सुरू होतो.",
        "executed": "{doc} मध्ये करार {v} रोजी केलेला/दिनांकित आहे. कागदपत्रात सुरुवातीची वेगळी तारीख दिलेली नाही, म्हणून हीच करार केल्याची तारीख आहे.",
        "explicit": "{doc} नुसार, हा करार {v} रोजी संपतो.",
        "calc": "{doc} मध्ये समाप्तीची तारीख थेट दिलेली नाही. हा {s} पासून सुरू होऊन {d} चालतो, त्यामुळे साधारण {v} रोजी संपेल.",
        "term": "{doc} मध्ये कराराचा कालावधी {v} सांगितला आहे.",
        "rent": "{doc} मध्ये भाडे {v} नमूद आहे.",
        "deposit": "{doc} मध्ये अनामत रक्कम {v} नमूद आहे.",
        "price": "{doc} मध्ये किंमत / प्रतिफल {v} नमूद आहे.",
        "notice": "{doc} मध्ये नोटीस कालावधी {v} नमूद आहे.",
        "penalty": "{doc} मध्ये उशिराचा / दंडाचा आकार {v} नमूद आहे.",
        "area": "{doc} मध्ये मालमत्तेचे क्षेत्रफळ {v} नमूद आहे.",
        "survey": "{doc} मध्ये सर्व्हे / मालमत्ता क्रमांक {v} आहे.",
        "parties": "{doc} मध्ये ही नावे नमूद आहेत: {v}.",
        "reg_yes": "{doc} मध्ये नोंदणीचा उल्लेख आहे.", "reg_no": "{doc} मध्ये नोंदणीचा स्पष्ट उल्लेख नाही.",
        "stamp_yes": "यात स्टॅम्प पेपर / मुद्रांक शुल्काचाही उल्लेख आहे.", "stamp_no": "यात स्टॅम्प पेपर / शुल्काचा स्पष्ट उल्लेख नाही.",
        "none": "मी तुमच्या {n} कागदपत्रांत शोधले, पण हे लिहिलेले आढळले नाही, म्हणून मी अंदाज करणार नाही.",
        "pass": "तुमच्या कागदपत्रांतील सर्वात जवळचे उतारे:",
        "unmatched": "तुमच्या कागदपत्रांत “{t}” आढळले नाही, म्हणून सर्वांत शोधले.",
        "nodocs": "तुम्ही अद्याप कोणतेही कागदपत्र अपलोड केलेले नाही, त्यामुळे मी फक्त कायदेशीर ज्ञानसंग्रहातून उत्तर देऊ शकतो.",
        "legal": "कायदेशीर पार्श्वभूमी (सामान्य माहिती, सल्ला नाही):", "quote": "कागदपत्रातून", "source": "कागदपत्र",
        "note": "उत्तरे तुमच्या स्वतःच्या कागदपत्रांतून घेतलेली आहेत. विश्वास ठेवण्यापूर्वी मूळ तपासा. हा कायदेशीर सल्ला नाही.",
        "and": " आणि ", "per_month": "दरमहा"},
}


def _values(intent, r, lang):
    t = T[lang]
    if intent in ("rent", "deposit", "price", "penalty"):
        parts = [fmt_amt(a, lang) for a in r["amounts"][:3]]
        if intent in ("deposit", "penalty"):
            parts += [fmt_dur(d, lang) for d in r["durations"][:2] if intent == "deposit" and not r["amounts"]]
        parts += [f"{p:g}%" for p in r["pcts"][:2]]
        return t["and"].join(dict.fromkeys(parts)) if parts else None
    if intent == "notice":
        return t["and"].join(fmt_dur(d, lang) for d in r["durations"][:2])
    if intent == "area":
        return ", ".join(a["raw"] for a in r["areas"][:3])
    if intent == "survey":
        return ", ".join(r["ids"][:4])
    if intent == "parties":
        return "; ".join(f"{p['name']} ({p['role']})" for p in r["parties"][:6])
    return None


def compose(intent, doc, r, lang):
    t, name = T[lang], doc["filename"]
    if intent == "start_date":
        return t[r["kind"]].format(doc=name, v=fmt_date(r["iso"], lang))
    if intent == "end_date":
        if r["kind"] == "explicit":
            return t["explicit"].format(doc=name, v=fmt_date(r["iso"], lang))
        return t["calc"].format(doc=name, v=fmt_date(r["iso"], lang), s=fmt_date(r["start"], lang), d=fmt_dur(r["dur"], lang))
    if intent == "term":
        return t["term"].format(doc=name, v=fmt_dur(r["dur"], lang))
    if intent == "floor":
        i = {"en": 0, "hi": 1, "mr": 2}[lang]
        fl = ORD[r["ord"]][i] if r["ord"] else r["raw"]
        flat = r["num"] or ""
        b = r["building"]
        if lang == "en":
            out = f"Flat No. {flat} is on the {fl} floor" + (f" of {b}" if b else "") + "."
            out += f" The document says the building has {r['total']} floors." if r["total"] else " The document does not say how many floors the building has in total."
        elif lang == "hi":
            out = f"फ्लैट नं. {flat} {fl} मंज़िल पर है" + (f" ({b} में)" if b else "") + "।"
            out += f" दस्तावेज़ के अनुसार इमारत में कुल {r['total']} मंज़िलें हैं।" if r["total"] else " दस्तावेज़ में इमारत की कुल मंज़िलों की संख्या नहीं दी गई है।"
        else:
            out = f"फ्लॅट क्र. {flat} {fl} मजल्यावर आहे" + (f" ({b} मध्ये)" if b else "") + "."
            out += f" कागदपत्रानुसार इमारतीत एकूण {r['total']} मजले आहेत." if r["total"] else " कागदपत्रात इमारतीचे एकूण मजले किती आहेत ते दिलेले नाही."
        return f"{name}: {out}"
    if intent == "registration":
        return " ".join([t["reg_yes" if r["reg"] else "reg_no"].format(doc=name), t["stamp_yes" if r["stamp"] else "stamp_no"]])
    v = _values(intent, r, lang)
    return t[intent].format(doc=name, v=v) if v else None


# --------------------------------------------------------------------- answer

def _llm(question, found, passages, lang):
    if not llm_chain.available():
        return None, None
    name = {"en": "English", "hi": "Hindi", "mr": "Marathi"}[lang]
    ctx = "\n\n".join(f"[{i + 1}] (file: {p['file']}) {p['text']}" for i, p in enumerate(passages))
    prompt = (f"You are a property-document assistant. Answer the user's question in simple {name} using ONLY the numbered "
              "passages from their uploaded documents. State the exact facts (dates, amounts, names) as written, cite like [1], and "
              "mention the file name. You may add a short plain-language explanatory sentence, but never add facts that are not in the "
              "passages. If the passages do not contain the answer, say it is not stated in the documents. No legal advice.\n\n"
              f"Facts already extracted by rules (verify against passages): {found}\n\nPassages:\n{ctx}\n\nQuestion: {question}")
    return llm_chain.generate(prompt, 700)


def _clip(s, n=380):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"


def _rule_answer(question, docs, lang="en", state=None, min_score=0.2, top_k=5):
    """docs: [{id, filename, text, analysis_id}]"""
    lang = lang if lang in T else "en"
    t = T[lang]
    out = {"answer": "", "doc_sources": [], "citations": [], "grounded": False, "engine": "template", "note": t["note"]}
    legal = bool(LEGAL_Q.search(question))
    if not docs:
        base = rag.answer(question, lang, state)
        base["answer"] = t["nodocs"] + "\n\n" + base["answer"]
        base["doc_sources"] = []
        return base
    focus, unmatched, hard = focus_docs(question, docs)
    intent = detect_intent(question)
    lines, sources, found_dbg = [], [], []

    def src(doc, quote):
        for i, s in enumerate(sources):
            if s["doc_id"] == doc["id"] and s["quote"] == quote:
                return s["n"]
        n = len(sources) + 1
        pg, para = locate(doc, quote)
        sources.append({"n": n, "doc_id": doc["id"], "analysis_id": doc.get("analysis_id"), "filename": doc["filename"], "quote": quote,
                        "page": pg, "para": f"P{pg}-{para}" if pg and para else (f"¶{para}" if para else None)})
        return n

    if hard:  # the user named a place/person that appears in none of the documents: do not answer from other documents
        out["answer"] = {"en": "I could not find “{t}” in any of your uploaded documents, so I cannot answer this from them.",
                         "hi": "आपके अपलोड किए दस्तावेज़ों में “{t}” नहीं मिला, इसलिए मैं इनसे उत्तर नहीं दे सकता।",
                         "mr": "तुमच्या अपलोड केलेल्या कागदपत्रांत “{t}” आढळले नाही, त्यामुळे मी यातून उत्तर देऊ शकत नाही."}[lang].format(t=", ".join(hard[:3]))
        out["doc_sources"], out["intent"] = [], None
        return out
    if unmatched and len(docs) > 1 and len(focus) == len(docs):
        lines.append(t["unmatched"].format(t=", ".join(unmatched[:3])))
    if intent:
        for d in focus[:8]:
            try:
                r = EXTRACT[intent](d, question)
            except Exception:
                r = None
            sent = compose(intent, d, r, lang) if r else None
            if sent:
                n = src(d, _clip(" ".join(r["evidence"])))
                lines.append(f"{sent} [{n}]")
                found_dbg.append(sent)
    passages = []
    allr = rank_chunks(question, make_chunks(focus), k=max(3, min(int(top_k), 10)), min_score=0.0)
    ranked = [x for x in allr if x[0] >= min_score]
    shown = ranked or (allr[:3] if found_dbg else [])  # a rule-extracted answer still shows its nearest passages
    out["results"] = [{"rank": i + 1, "doc_id": c["doc"]["id"], "analysis_id": c["doc"].get("analysis_id"), "filename": c["doc"]["filename"],
                       "page": c.get("page"), "para": f"P{c['page']}-{c['para']}" if c.get("page") else f"¶{c['para']}",
                       "score": round(sc, 3), "text": _clip(c["text"], 500)} for i, (sc, c) in enumerate(shown)]
    for s, c in ranked:
        passages.append({"file": c["doc"]["filename"], "text": _clip(c["text"], 600), "doc": c["doc"]})
    if not found_dbg:
        if ranked:
            lines.append(t["pass"])
            for p in passages[:3]:
                lines.append(f"[{src(p['doc'], _clip(p['text']))}] {p['file']}: “{_clip(p['text'], 300)}”")
            out["grounded"] = True
        else:
            lines.append(t["none"].format(n=len(focus)))
            out["low_confidence"] = True
            legal = True  # nothing in the documents: fall back to legal background
    else:
        out["grounded"] = True
        txt, prov = _llm(question, found_dbg, passages or [{"file": s["filename"], "text": s["quote"]} for s in sources], lang)
        if txt:
            lines, out["engine"] = [txt], prov
    if legal:
        hits = rag.search(question, state=state, k=3, min_score=0.12 if LEGAL_Q.search(question) else 0.25)
        if hits:
            lines.append("\n" + t["legal"])
            for i, h in enumerate(hits):
                lines.append(f"({chr(97 + i)}) {h['title']} — {_clip(h['text'], 260)}")
            out["citations"] = [{"n": chr(97 + i), "title": h["title"], "law": h["law"], "section": h["section"], "source_url": h["source_url"]}
                                for i, h in enumerate(hits)]
    out["answer"] = "\n".join(lines)
    out["doc_sources"] = sources
    out["intent"] = intent
    return out


# ======================================================================================
# LLM-first conversational answering (understand the question -> read the documents -> reply like a person)
# The rule-based engine above stays as the offline / failure fallback and supplies hints.
# ======================================================================================
import os

FULLDOC_CHARS = int(os.getenv("ASSIST_FULLDOC_CHARS", "16000"))
LANG_NAME = {"en": "English", "hi": "Hindi (Devanagari)", "mr": "Marathi (Devanagari)"}


def _norm(x):
    return re.sub(r"\s+", " ", x or "").strip().lower()


def _understand(question, history, lang):
    """Resolve follow-ups ('this place') and expand the question with synonyms for retrieval. Returns list of search strings."""
    hist = "\n".join(f"{'User' if h.get('role') == 'user' else 'Assistant'}: {str(h.get('text', ''))[:300]}" for h in (history or [])[-4:])
    prompt = ("A user is asking questions about their uploaded property documents (sale deeds, rental/lease agreements, 7/12 extracts, etc.). "
              "Rewrite the latest question as ONE complete standalone question in English (resolve pronouns/follow-ups using the conversation), "
              "then give 3 short keyword search phrases that would find the answer in such documents (include synonyms, e.g. floor/storey, "
              "rent/licence fee, deposit/advance, start/commence, Devanagari terms if the question is Hindi/Marathi).\n"
              f"Conversation so far:\n{hist or '(none)'}\n\nLatest question: {question}\n\n"
              'Return ONLY JSON: {"standalone": "...", "queries": ["...", "...", "..."]}')
    txt, _ = llm_chain.generate(prompt, 300, json_mode=True)
    try:
        j = json.loads(re.search(r"\{.*\}", txt, re.S).group(0))
        return str(j.get("standalone") or question), [str(x) for x in j.get("queries", [])][:4]
    except Exception:
        return question, []


def _passages(question, focus, extra_queries, k=8):
    """Whole pages when the selected documents are small (the model then 'reads' them), otherwise the best chunks."""
    total = sum(len(d["text"] or "") for d in focus)
    out = []
    if total <= FULLDOC_CHARS:
        for d in focus:
            pages, numbered = _pages(d)
            for pi, ptxt in enumerate(pages):
                if ptxt.strip():
                    out.append({"doc": d, "page": pi + 1 if numbered else None, "text": ptxt.strip(), "score": 1.0})
        return out, "full"
    chunks = make_chunks(focus)
    best = {}
    for q in [question] + extra_queries:
        for sc, c in rank_chunks(q, chunks, k=k, min_score=0.0):
            key = id(c)
            if key not in best or sc > best[key][0]:
                best[key] = (sc, c)
    ranked = sorted(best.values(), key=lambda x: -x[0])[:k]
    seen_docs = {c["doc"]["id"] for _, c in ranked}
    heads = [(0.0, c) for c in chunks if c["kind"] == "head" and c["doc"]["id"] not in seen_docs][:3]
    for sc, c in ranked + heads:
        out.append({"doc": c["doc"], "page": c.get("page"), "text": c["text"], "score": sc, "para": c.get("para")})
    return out, "chunks"


def _find_quote(quote, passage_text):
    q, p = _norm(quote), _norm(passage_text)
    if q and q in p:
        return True
    return bool(q) and len(q) > 15 and fuzz.partial_ratio(q, p) >= 90


def conversational(question, docs, lang="en", state=None, history=None, hints=None):
    """Returns an answer dict, or None when no LLM is available / every provider failed."""
    if not llm_chain.available() or not docs:
        return None
    t = T[lang]
    focus, unmatched, hard = focus_docs(question, docs)
    standalone, queries = (_understand(question, history, lang) if sum(len(d["text"] or "") for d in focus) > FULLDOC_CHARS or history
                           else (question, []))
    if standalone != question:  # a resolved follow-up may name a place the raw question did not
        f2, _, _ = focus_docs(standalone, docs)
        focus = f2 if len(f2) < len(focus) else focus
    passages, mode = _passages(standalone, focus, queries)
    legal_hits = rag.search(standalone, state=state, k=3, min_score=0.12) if LEGAL_Q.search(standalone + " " + question) else []
    blocks, srcmap = [], {}
    for i, p in enumerate(passages, 1):
        loc_ = f"page {p['page']}" if p.get("page") else "text"
        blocks.append(f"[{i}] FILE: {p['doc']['filename']} ({loc_})\n{p['text']}")
        srcmap[i] = ("doc", p)
    n = len(passages)
    for j, h in enumerate(legal_hits, 1):
        blocks.append(f"[{n + j}] LAW (general legal knowledge base, {h['law']} {h['section']}): {h['title']} — {h['text']}")
        srcmap[n + j] = ("law", h)
    hist = "\n".join(f"{'User' if h.get('role') == 'user' else 'Assistant'}: {str(h.get('text', ''))[:400]}" for h in (history or [])[-4:])
    note = ""
    if hard:
        note = f"Note: the user mentions {', '.join(hard)} which does not appear in any selected document.\n"
    prompt = (
        "You are SignSure's property-document assistant: warm, clear and knowledgeable, like a friendly legal assistant who has read the "
        "user's documents. Passages from those documents are numbered below with file and page.\n\n"
        "How to answer:\n"
        "1. First work out what the user really means (floor = storey; 'flat 501' = 'Flat No. 501'; use the conversation for follow-ups).\n"
        f"2. Reply in natural, human sentences in {LANG_NAME[lang]}, the way a helpful person would speak. Lead with the direct answer, then add "
        "the useful related details from the documents (e.g. building name, which floor, area, dates, amounts) and, where it matters, say "
        "plainly what the documents do NOT state (e.g. 'the document does not say how many floors the building has').\n"
        "3. Facts about the documents must come ONLY from the passages. Never invent numbers, dates or names. If it is not there, say so and "
        "mention what the documents do say about the topic. You may do simple arithmetic on stated numbers (end date, totals) and show it.\n"
        "4. You may explain legal words in plain language. LAW passages are general information: if you use them say it is general information, not advice.\n"
        "5. Keep it concise (usually 2-5 sentences). Put the passage number like [1] right after each fact it supports. Do not paste long quotes.\n\n"
        f"{note}Conversation so far:\n{hist or '(none)'}\n\nPassages:\n" + "\n\n".join(blocks) +
        f"\n\nUser question: {question}\n(Understood as: {standalone})\n\n"
        'Return ONLY JSON: {"answer": "<your reply>", "citations": [{"n": <passage number>, "quote": "<exact words copied from that passage supporting the answer>"}]}')
    txt, prov = llm_chain.generate(prompt, 900, json_mode=True)
    if not txt:
        return None
    answer_txt, cites = txt, []
    try:
        j = json.loads(re.search(r"\{.*\}", txt, re.S).group(0))
        answer_txt, cites = str(j.get("answer") or "").strip(), j.get("citations") or []
    except Exception:
        pass
    if not answer_txt:
        return None
    used = {int(x) for x in re.findall(r"\[(\d+)\]", answer_txt)} | {int(c.get("n")) for c in cites if str(c.get("n", "")).isdigit()}
    quotes = {int(c["n"]): str(c.get("quote", "")) for c in cites if str(c.get("n", "")).isdigit()}
    sources, law_cites = [], []
    for num in sorted(u for u in used if u in srcmap):
        kind, obj = srcmap[num]
        if kind == "doc":
            q = quotes.get(num, "")
            q = _clip(q if _find_quote(q, obj["text"]) else obj["text"], 300)
            pg, para = locate(obj["doc"], q)
            sources.append({"n": num, "doc_id": obj["doc"]["id"], "analysis_id": obj["doc"].get("analysis_id"), "filename": obj["doc"]["filename"],
                            "quote": q, "page": obj.get("page") or pg, "para": f"P{pg}-{para}" if pg and para else (f"¶{para}" if para else None),
                            "verified": _find_quote(quotes.get(num, ""), obj["text"])})
        else:
            law_cites.append({"n": num, "title": obj["title"], "law": obj["law"], "section": obj["section"], "source_url": obj["source_url"]})
    results = [{"rank": i + 1, "doc_id": p["doc"]["id"], "analysis_id": p["doc"].get("analysis_id"), "filename": p["doc"]["filename"], "page": p.get("page"),
                "para": f"P{p['page']}-{p.get('para') or 1}" if p.get("page") else "", "score": round(p["score"], 3), "text": _clip(p["text"], 500)}
               for i, p in enumerate(passages[:8])]
    # unlike the template engine, the *model* decides relevance, so nothing is cut by the min-score slider here
    return {"answer": answer_txt, "doc_sources": sources, "citations": law_cites, "results": results, "grounded": bool(sources),
            "engine": prov, "mode": mode, "note": t["note"], "intent": None}


def answer(question, docs, lang="en", state=None, min_score=0.2, top_k=5, history=None):
    """Public entry point: conversational LLM answer when a provider works, otherwise the rule-based engine."""
    lang = lang if lang in T else "en"
    rule = _rule_answer(question, docs, lang, state, min_score, top_k)
    try:
        conv = conversational(question, docs, lang, state, history)
    except Exception:
        conv = None
    if conv:
        conv["fallback_facts"] = rule.get("answer", "") if not conv["doc_sources"] else ""
        return conv
    if docs and not llm_chain.available():
        rule["llm_hint"] = {"en": "Tip: add GEMINI_API_KEY or GROQ_API_KEY in .env to get natural, conversational answers like a chat assistant.",
                            "hi": "सुझाव: चैट-सहायक जैसे स्वाभाविक उत्तर पाने के लिए .env में GEMINI_API_KEY या GROQ_API_KEY जोड़ें।",
                            "mr": "सूचना: चॅट-सहाय्यकासारखी नैसर्गिक उत्तरे मिळवण्यासाठी .env मध्ये GEMINI_API_KEY किंवा GROQ_API_KEY जोडा."}[lang]
    elif docs:
        rule["llm_hint"] = {"en": "The AI service did not respond just now, so this is the basic (non-conversational) answer.",
                            "hi": "AI सेवा अभी उत्तर नहीं दे सकी, इसलिए यह सामान्य (गैर-संवादात्मक) उत्तर है।",
                            "mr": "AI सेवा आत्ता प्रतिसाद देऊ शकली नाही, म्हणून हे साधे (संवादरूप नसलेले) उत्तर आहे."}[lang]
    return rule
