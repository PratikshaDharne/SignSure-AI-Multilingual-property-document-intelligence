"""Module 2 - Legal clause intelligence (segmentation, NER, categories,
obligations/conditions, dates / amounts / penalties).

Implemented with deterministic regex + keyword models so it runs offline and is
fully explainable. `extract_entities` is the single integration point if you
want to swap in spaCy / Legal-BERT NER later.
"""
import re
from datetime import datetime

DEV = "[\u0900-\u0963\u0966-\u097F]"  # Devanagari letters/marks without danda and digits
ROLE_MAP_DEV = {
    "विक्रेता": "Vendor", "क्रेता": "Purchaser", "खरीदार": "Purchaser", "खरेदीदार": "Purchaser",
    "किरायेदार": "Tenant", "भाडेकरू": "Tenant", "मकान मालिक": "Landlord", "मकानमालिक": "Landlord", "घरमालक": "Landlord",
    "पट्टादाता": "Lessor", "पट्टेदार": "Lessee",
}
_DEV_ROLE_RE = re.compile(r"\(([^)]{0,90}?)(" + "|".join(sorted(ROLE_MAP_DEV, key=len, reverse=True)) + r")")
_DEV_TITLE_RE = re.compile(rf"(?<!{DEV})(?:श्रीमती|श्री|ग्री|सौ|कुमारी|कु)\.?[ \t]*({DEV}+[ \t]+{DEV}+(?:[ \t]+{DEV}+)?)")
_DEV_STOP = {"आयु", "वय", "उम्र", "आयू", "व्यवसाय", "निवासी", "राहणार", "रहनेवाला", "रहिवासी", "पुत्र", "पुत्री", "आणि", "और",
             "वर्ष", "वर्षे", "वर्षीय", "श्रीमती", "श्री", "सौ"}
DEV_OWNER_RE = re.compile(rf"(?:मालक|धारक|खातेदार|भूधारक|भोगवटादार|स्वामी)\s*[:\-]?\s*(?:श्रीमती|श्री|सौ)\.?\s*({DEV}+[ \t]+{DEV}+)")

ROLES = [
    "Vendor", "Seller", "Purchaser", "Vendee", "Buyer", "Landlord", "Lessor", "Tenant", "Lessee",
    "Licensor", "Licensee", "Principal", "Agent", "Attorney", "Owner", "Mortgagor", "Mortgagee",
    "Executant", "Transferor", "Transferee", "Donor", "Donee",
]
_ROLE_RE = "|".join(ROLES)
_TITLE = r"(?:(?:Mr|Mrs|Ms|Shri|Smt|Sri|Dr|Late|M/s)\.?[ \t]+)?"
_NAME = _TITLE + r"[A-Z][A-Za-z.ऀ-ॿ]+(?:[ \t]+[A-Z][A-Za-z.ऀ-ॿ]+){1,3}"

PARTY_RES = [
    re.compile(rf"({_NAME})\s*,?\s*\(\s*(?:hereinafter\s+)?(?:called\s+|referred\s+to\s+as\s+)?(?:the\s+)?[\"“”']?({_ROLE_RE})", 0),
    re.compile(rf"\bI,?\s+({_NAME})\s*\(\s*(?:the\s+)?(Principal)", 0),
    re.compile(rf"(?:Landlord|Lessor|Licensor|Vendor|Seller|Purchaser|Vendee|Buyer|Tenant|Lessee|Licensee|Principal|Agent|Attorney)\s*[:\-]\s*({_NAME})", 0),
]
OWNER_RES = [
    re.compile(rf"(?i:Owner(?:'s)?\s*(?:name)?|Holder(?:\s*\(occupant\))?|Name\s+of\s+(?:the\s+)?owner|in\s+the\s+name\s+of|Assessee|Khatedar|Occupant)\s*[:\-]?\s*({_NAME})"),
]
SURVEY_RE = re.compile(r"(?:\bSurvey|\bGat|\bCTS|\bKhasra|\bHissa|\bS\.?\s?No\.?|सर्वे|सर्व्हे|गट|खसरा)\s*(?:No\.?|Number|Nos\.?|नं\.?|नंबर|क्र\.?|क्रमांक)?\s*[:\-]?\s*(\d+(?:\s?[/\-]\s?\d+[A-Za-z]?)*)", re.I)
PROPID_RE = re.compile(r"(?:Property\s*(?:ID|No\.?|Number)|PID|Khata\s*(?:No\.?|Number)|Assessment\s*No\.?)\s*[:\-]?\s*([A-Za-z0-9][A-Za-z0-9/\-]*\d[A-Za-z0-9/\-]*)", re.I)
AREA_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(sq\.?\s?(?:ft|feet|m|mtr|metres?|meters?|yards?|yd)\.?|square\s+(?:feet|meters?|metres?|yards?)|hectares?|acres?|gunthas?|ares?|वर्ग\s*फ[ीि]?ट|वर्ग\s*फुट|चौरस\s*फू?ट|चौ\.?\s*फ[ूीि]?ट|वर्ग\s*मीटर|चौरस\s*मीटर|चौ\.?\s*मी\.?)(?![\w\u0900-\u097F])", re.I)
AMOUNT_RE = re.compile(r"(?:Rs\.?|INR|₹|Rupees|रु\.?|रुपये|रुपए)\s*(\d[\d,]*(?:\.\d+)?)(?:\s*/-)?", re.I)
PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|per\s*cent|percent)", re.I)
_WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
            "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30, "ninety-nine": 99, "ninety nine": 99}
_NUMW = "|".join(sorted(_WORDNUM, key=len, reverse=True))
DURATION_RE = re.compile(rf"(?<![\w/-])(\d+|{_NUMW})\s*(?:\(\d+\)\s*)?(?:(day|week|month|year)s?\b|((?:दिन|दिवस|माह|महीन|महिन|वर्ष|साल|सप्ताह|आठवड)[\u0900-\u0963]*))", re.I)
_DEV_UNIT = (("दिन", "day"), ("दिवस", "day"), ("माह", "month"), ("महीन", "month"), ("महिन", "month"), ("वर्ष", "year"), ("साल", "year"), ("सप्ताह", "week"), ("आठवड", "week"))
_DEV_MONTHS = {"जनवरी": 1, "जानेवारी": 1, "फरवरी": 2, "फेब्रुवारी": 2, "मार्च": 3, "अप्रैल": 4, "एप्रिल": 4, "मई": 5, "मे": 5, "जून": 6,
               "जुलाई": 7, "जुलै": 7, "अगस्त": 8, "ऑगस्ट": 8, "सितंबर": 9, "सितम्बर": 9, "सप्टेंबर": 9, "अक्टूबर": 10, "ऑक्टोबर": 10,
               "नवंबर": 11, "नवम्बर": 11, "नोव्हेंबर": 11, "दिसंबर": 12, "दिसम्बर": 12, "डिसेंबर": 12}
_DEV_M_RE = "|".join(sorted(_DEV_MONTHS, key=len, reverse=True))
_MONTHS = "Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?"
DATE_RES = [
    re.compile(r"\b(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})\b"),
    re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:day\s+of\s+)?({_MONTHS}|{_DEV_M_RE})[,\s]+(\d{{4}})(?!\d)", re.I),
]
OBLIGATION_RE = re.compile(r"\b(shall|must|is\s+liable|are\s+liable|agrees?\s+to|undertakes?|will\s+pay|is\s+required|responsible\s+for|covenants?)\b|(?:करेगा|करेगी|देगा|देगी|करेंगे|वहन\s*करेगा|उत्तरदायी|जबाबदार|करेल|देईल|भरेल|बंधनकारक|द्यावे\s*लागेल|देना\s*होगा)", re.I)
CONDITION_RE = re.compile(r"\b(if|provided\s+that|in\s+case|in\s+the\s+event|unless|subject\s+to|upon|on\s+failure|failing\s+which)\b|(?:यदि|अगर|स्थिति\s*में|जर\b|शर्त|अधीन)", re.I)
PENALTY_RE = re.compile(r"\b(penalt(?:y|ies)|forfeit\w*|liquidated\s+damages|late\s+fee|default\s+interest|interest\s+at|fine|damages|re-?entry|eviction)\b|(?:जुर्माना|दंड|ब्याज|व्याज|जब्त|जप्त|हर्जाना|विलंब)", re.I)

CATEGORIES = {
    "payment": ["rent", "consideration", "payable", "payment", "paid", "premium", "license fee", "licence fee", "instalment", "installment"],
    "deposit": ["deposit", "refund", "advance", "earnest"],
    "term": ["term of", "period of", "commence", "tenure", "duration", "lock-in", "lock in", "expire"],
    "termination": ["terminate", "termination", "vacate", "notice period", "determination", "cancel", "revoke"],
    "penalty": ["penalty", "forfeit", "liquidated", "late fee", "default", "re-entry", "damages", "fine"],
    "indemnity": ["indemnif", "hold harmless", "claims arising", "liable for all"],
    "title_warranty": ["title", "free from encumbrance", "marketable", "clear and", "mortgage", "lien", "charge"],
    "possession": ["possession", "handover", "hand over", "vacant"],
    "maintenance": ["maintenance", "repair", "electricity", "water charges", "society", "utilities"],
    "use_restriction": ["use of the", "shall not use", "residential purpose", "commercial purpose", "nuisance", "alteration", "structural"],
    "transfer_sublet": ["sublet", "sub-let", "assign", "transfer of", "subletting"],
    "registration_stamp": ["stamp duty", "registration", "sub-registrar", "registered", "stamp"],
    "renewal_escalation": ["renew", "escalation", "increase", "enhance", "revision of rent"],
    "dispute": ["arbitrat", "jurisdiction", "dispute", "courts at", "governing law"],
    "authority": ["attorney", "on my behalf", "appoint", "authorised", "authorized", "empower"],
    "general": [],
}

for _k, _v in {'payment': ['प्रतिफल', 'मोबदला', 'भुगतान', 'किराया', 'भाडे', 'देय'], 'deposit': ['सुरक्षा जमा', 'जमानत', 'अनामत', 'अग्रिम', 'बयाणा', 'लौटा', 'परत केली'], 'term': ['अवधि', 'कालावधी', 'प्रारंभ', 'लॉक-इन'], 'termination': ['समाप्त', 'समाप्ती', 'लिखित सूचना', 'लेखी नोटीस', 'रद्द', 'संपुष्टात'], 'penalty': ['जुर्माना', 'दंड', 'विलंब', 'ब्याज', 'व्याज', 'जब्त', 'जप्त', 'हर्जाना'], 'indemnity': ['क्षतिपूर्ति', 'नुकसानभरपाई', 'भरपाई'], 'title_warranty': ['स्वामित्व', 'मालकीहक्क', 'बंधक', 'गहाण', 'बोजा', 'धारणाधिकार', 'भारों से मुक्त'], 'possession': ['कब्ज़ा', 'कब्जा', 'ताबा'], 'maintenance': ['रखरखाव', 'देखभाल', 'मरम्मत', 'दुरुस्ती', 'बिजली', 'वीज', 'सोसायटी'], 'use_restriction': ['आवासीय', 'निवासी कारण', 'संरचनात्मक', 'उपयोग केवल', 'वापर फक्त'], 'transfer_sublet': ['उप-किराये', 'उपकिराये', 'उपभाड्याने', 'उप-भाड्याने'], 'registration_stamp': ['स्टाम्प', 'स्टॅम्प', 'मुद्रांक', 'पंजीकरण', 'पंजीयक', 'नोंदणी', 'निबंधक'], 'renewal_escalation': ['नवीनीकरण', 'नूतनीकरण', 'वृद्धि', 'वाढ'], 'dispute': ['विवाद', 'वाद', 'न्यायालय', 'क्षेत्राधिकार', 'कार्यक्षेत्र', 'मध्यस्थता', 'लवाद'], 'authority': ['मुखत्यार', 'अटॉर्नी', 'अधिकार प्रदान']}.items():
    CATEGORIES[_k].extend(_v)

_NUM_CLAUSE_START = re.compile(r"^\s*(?:\(?\d{1,2}[\.\)]\s+|\(?[a-z]\)\s+|\(?[ivx]{1,4}\)\s+|clause\s+\d+|article\s+\d+|\d{1,2}\.\d{1,2}\s+)", re.I)


def segment_clauses(text: str, max_len=900):
    """Split into clauses: numbered / lettered paragraphs first, else sentences."""
    paras = [p.strip() for p in re.split(r"\n\s*\n|\n(?=\s*(?:\(?\d{1,2}[\.\)]|\([a-z]\)|clause\s+\d+|article\s+\d+))", text, flags=re.I) if p and p.strip()]
    clauses = []
    for p in paras:
        p = re.sub(r"\s+", " ", p)
        if len(p) <= max_len:
            clauses.append(p)
        else:
            sentences = re.split(r"(?<=[.;])\s+(?=[A-Z(])", p)
            buf = ""
            for s in sentences:
                if len(buf) + len(s) > max_len and buf:
                    clauses.append(buf.strip())
                    buf = s
                else:
                    buf = f"{buf} {s}".strip()
            if buf:
                clauses.append(buf)
    # merge tiny fragments (headings) into following clause
    merged = []
    carry = ""
    for c in clauses:
        if len(c) < 40 and not _NUM_CLAUSE_START.match(c):
            carry = f"{carry} {c}".strip()
            continue
        merged.append(f"{carry} {c}".strip() if carry else c)
        carry = ""
    if carry:
        merged.append(carry)
    return [c for c in merged if len(c) >= 25]


def categorize(clause: str) -> str:
    t = clause.lower()
    best, best_score = "general", 0
    head = t[:28]  # clause headings ("Security deposit.", "समाप्ति।") are strong signals
    for cat, words in CATEGORIES.items():
        score = sum((2 if w in t else 0) + (4 if w in head else 0) for w in words)
        if score > best_score:
            best, best_score = cat, score
    return best


def _num(s):
    return float(s.replace(",", ""))


def parse_date(raw: str):
    for i, rx in enumerate(DATE_RES):
        m = rx.search(raw)
        if not m:
            continue
        try:
            if i == 0:
                d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            else:
                d, y = int(m.group(1)), int(m.group(3))
                mo = _DEV_MONTHS.get(m.group(2)) or datetime.strptime(m.group(2)[:3].title(), "%b").month
            return datetime(y, mo, d).date().isoformat()
        except ValueError:
            return None
    return None


def _durations(text):
    out = []
    for m in DURATION_RE.finditer(text):
        n = m.group(1).lower()
        n = int(n) if n.isdigit() else _WORDNUM.get(n)
        if n is None:
            continue
        unit = m.group(2).lower() if m.group(2) else next((u for k, u in _DEV_UNIT if m.group(3).startswith(k)), "month")
        out.append({"value": n, "unit": unit, "raw": m.group(0)})
    return out


def _clean_name(n: str) -> str:
    n = re.sub(rf"^{_TITLE}", "", n.strip())
    return re.sub(r"\s+", " ", n).strip(" .,")


_STOP_FIRST = {"This", "The", "Deed", "Sale", "Agreement", "Between", "Made", "At", "By", "And", "Rental", "Lease"}


def _party_name(n: str) -> str:
    words = _clean_name(n).split()
    while words and words[0].title() in _STOP_FIRST:
        words = words[1:]
    return " ".join(words)


_EN_ROLE_RE = re.compile(rf"\(\s*(?:hereinafter\s+)?(?:called\s+|referred\s+to\s+as\s+)?[\"“”'‘’]*\s*(?:the\s+)?[\"“”'‘’]*\s*({_ROLE_RE})")
_EN_TITLED_NAME = re.compile(r"(?<![A-Za-z])(?:Mr|Mrs|Ms|Miss|Shri|Smt|Sri|Dr|M/s)\.?[ \t]+((?:[A-Z][A-Za-z.]+)(?:[ \t]+[A-Z][A-Za-z.]+){1,3})")


def _en_parties(flat: str):
    """Deed-style English: 'Mr. <Name>, aged 52 years, residing at ... (hereinafter called “the Vendor”)'."""
    out = []
    for m in _EN_ROLE_RE.finditer(flat):
        window = flat[max(0, m.start() - 450): m.start()]
        k = window.rfind(")")
        if k != -1:
            window = window[k + 1:]
        tm = _EN_TITLED_NAME.search(window)
        if tm:
            out.append({"name": _party_name(tm.group(1)), "role": m.group(1).title()})
    return out


def _dev_parties(flat: str):
    """Hindi/Marathi party extraction: '<title> <name> ... (… "<role>" …)'."""
    out = []
    for m in _DEV_ROLE_RE.finditer(flat):
        window = flat[max(0, m.start() - 450): m.start()]
        k = window.rfind(")")
        if k != -1:
            window = window[k + 1:]
        tm = _DEV_TITLE_RE.search(window)
        if not tm:
            continue
        words = []
        for w in tm.group(1).split():
            if w in _DEV_STOP:
                break
            words.append(w)
        if len(words) >= 2:
            out.append({"name": " ".join(words), "role": ROLE_MAP_DEV[m.group(2)]})
    return out


def extract_entities(text: str) -> dict:
    flat = re.sub(r"[ \t]+", " ", text)  # keep newlines: names must not run across lines
    parties, seen = [], set()
    for rx in PARTY_RES:
        for m in rx.finditer(flat):
            name, role = _party_name(m.group(1)), m.group(2).title() if m.lastindex >= 2 else "Party"
            if len(name.split()) < 2 or (name.lower(), role) in seen:
                continue
            seen.add((name.lower(), role))
            parties.append({"name": name, "role": role})
    for pty in _en_parties(flat) + _dev_parties(flat):
        if (pty["name"].lower(), pty["role"]) not in seen:
            seen.add((pty["name"].lower(), pty["role"]))
            parties.append(pty)
    owners = []
    for m in DEV_OWNER_RE.finditer(flat):
        owners.append(m.group(1).strip())
    for rx in OWNER_RES:
        for m in rx.finditer(flat):
            n = _party_name(m.group(1))
            if len(n.split()) >= 2 and n.lower() not in [o.lower() for o in owners]:
                owners.append(n)
    dates = []
    for rx in DATE_RES:
        for m in rx.finditer(flat):
            iso = parse_date(m.group(0))
            if iso:  # drop look-alikes such as property IDs (45-2-1182)
                dates.append({"raw": m.group(0), "iso": iso})
    amounts = [{"raw": m.group(0).strip(), "value": _num(m.group(1))} for m in AMOUNT_RE.finditer(flat)]
    areas = [{"raw": m.group(0), "value": _num(m.group(1)), "unit": re.sub(r"[\s.]", "", m.group(2).lower())} for m in AREA_RE.finditer(flat)]
    survey = []
    for m in SURVEY_RE.finditer(flat):
        v = re.sub(r"\s", "", m.group(1))
        if v not in survey:
            survey.append(v)
    propids = []
    for m in PROPID_RE.finditer(flat):
        if m.group(1) not in propids:
            propids.append(m.group(1))
    return {
        "parties": parties,
        "owners": owners,
        "dates": dates[:30],
        "amounts": amounts[:40],
        "percentages": [float(m.group(1)) for m in PERCENT_RE.finditer(flat)][:20],
        "durations": _durations(flat)[:20],
        "areas": areas[:10],
        "survey_numbers": survey[:10],
        "property_ids": propids[:10],
        "has_stamp_paper": bool(re.search(r"e-?stamp|stamp\s+paper|stamp\s+duty\s+paid|non-?judicial|ई-?स्ट[ाॅेें]*म्?प|स्टाम्प\s*(?:पेपर|शुल्क)|स्टॅम्प\s*पेपर|मुद्रांक\s*शुल्क", flat, re.I)),
        "has_registration": bool(re.search(r"registered\s+(?:before|at|with|under)|registration\s+(?:no|number)|document\s+no\.?\s*\d+|sub-?registrar|उप-?पंजीयक|उप-?निबंधक|दुय्यम\s*निबंधक|पंजीकृत|नोंदणीकृत|पंजीकरण\s*अधिनियम|नोंदणी\s*अधिनियम", flat, re.I)),
        "has_witness": bool(re.search(r"witness(?:es)?|साक्षी|गवाह", flat, re.I)),
        "has_signature_block": bool(re.search(r"signed|signature|in\s+witness\s+whereof|हस्ताक्षर|सह्या|सही", flat, re.I)),
    }


def analyse_clauses(text: str, max_clauses=80):
    out = []
    for i, c in enumerate(segment_clauses(text)[:max_clauses], 1):
        ents = {
            "amounts": [m.group(0).strip() for m in AMOUNT_RE.finditer(c)],
            "percentages": [m.group(0) for m in PERCENT_RE.finditer(c)],
            "durations": [d["raw"] for d in _durations(c)],
            "dates": [m.group(0) for rx in DATE_RES for m in rx.finditer(c) if parse_date(m.group(0))],
        }
        out.append({
            "id": i,
            "text": c,
            "category": categorize(c),
            "is_obligation": bool(OBLIGATION_RE.search(c)),
            "is_conditional": bool(CONDITION_RE.search(c)),
            "has_penalty": bool(PENALTY_RE.search(c)),
            "entities": ents,
        })
    return out
