"""Charges & prices table: every amount, percentage or fee a document says will be paid or applied
(rent, deposit, maintenance, late fee / penalty, price, brokerage, stamp duty, rent increase ...),
with how often it applies and the condition that triggers it (e.g. Rs. 2,000 if rent is not paid within 30 days).
Rule-based and quote-backed: each row carries the exact clause it came from and its page.
"""
import re

from . import clauses as C
from .docqa import fmt_amt, fmt_dur, locate, sentences

TYPES = [  # (code, regex) - first match wins, so specific/trigger types come before the plain ones
    ("penalty", r"penalt|late\s+(?:fee|payment|charge)|delay|default|fine\b|liquidated|interest\s+(?:at|of|@)|जुर्माना|दंड|विलंब|उशीर|ब्याज|व्याज"),
    ("deposit", r"deposit|earnest|सुरक्षा\s*जमा|जमा\s*राशि|सिक्योरिटी|डिपॉज़िट|डिपॉझिट|अनामत|जमानत|बयाना"),
    ("escalation", r"increase|escalat|enhance|revised|hike|वृद्धि|बढ़|बढ|वाढ|सुधारित|संशोधित"),
    ("maintenance", r"maintenance|society\s+charges|service\s+charge|common\s+area|देखभाल|रखरखाव|मेंटेनन"),
    ("brokerage", r"brokerage|commission|दलाली|कमीशन"),
    ("stamp", r"stamp\s+duty|registration\s+(?:fee|charge)|स्टांप\s*शुल्क|मुद्रांक|नोंदणी\s*शुल्क|पंजीकरण\s*शुल्क"),
    ("utilities", r"electricity|water\s+(?:bill|charge)|utility|utilities|बिजली|वीज|पानी"),
    ("price", r"consideration|sale\s+(?:price|amount)|purchase\s+price|total\s+price|price|प्रतिफल|कीमत|मूल्य|किंमत|मोबदला|विक्री\s*रक्कम"),
    ("rent", r"rent|licen[cs]e\s+fee|compensation|किराया(?!दार)|भाडे(?!करू)|भाडं|भाड्या|किराये(?!दार)"),
    ("advance", r"advance|token|अग्रिम|आगाऊ"),
]
TYPE_RES = [(c, re.compile(r, re.I)) for c, r in TYPES]

LABELS = {
    "en": {"penalty": "Late fee / penalty", "deposit": "Security deposit", "escalation": "Rent increase", "maintenance": "Maintenance",
           "brokerage": "Brokerage", "stamp": "Stamp duty / registration", "utilities": "Utilities", "price": "Sale price / consideration",
           "advance": "Advance / token", "rent": "Rent / licence fee", "other": "Other charge"},
    "hi": {"penalty": "विलंब शुल्क / जुर्माना", "deposit": "सिक्योरिटी डिपॉज़िट", "escalation": "किराये में वृद्धि", "maintenance": "रखरखाव",
           "brokerage": "दलाली", "stamp": "स्टांप शुल्क / पंजीकरण", "utilities": "बिजली-पानी आदि", "price": "बिक्री मूल्य / प्रतिफल",
           "advance": "अग्रिम / टोकन", "rent": "किराया / लाइसेंस शुल्क", "other": "अन्य शुल्क"},
    "mr": {"penalty": "विलंब शुल्क / दंड", "deposit": "अनामत रक्कम", "escalation": "भाडेवाढ", "maintenance": "देखभाल खर्च",
           "brokerage": "दलाली", "stamp": "मुद्रांक शुल्क / नोंदणी", "utilities": "वीज-पाणी इ.", "price": "विक्री किंमत / मोबदला",
           "advance": "आगाऊ / टोकन", "rent": "भाडे / परवाना शुल्क", "other": "इतर शुल्क"},
}
FREQ = {
    "en": {"month": "per month", "year": "per year", "day": "per day", "once": "one time", "each": "each time it applies"},
    "hi": {"month": "प्रति माह", "year": "प्रति वर्ष", "day": "प्रति दिन", "once": "एक बार", "each": "हर बार लागू होने पर"},
    "mr": {"month": "दरमहा", "year": "दरवर्षी", "day": "दररोज", "once": "एकदाच", "each": "प्रत्येक वेळी लागू झाल्यास"},
}
COND = {
    "en": {"late": "If payment is delayed{d}", "early": "If the tenant leaves/terminates before {d}", "default": "On breach / default",
           "refund": "Refundable within {d} after vacating", "regular": "Regular payment", "start": "Paid at the start", "price": "Payable for the transfer of the property",
           "increase": "When the rent is increased", "forfeit": "Forfeited (not returned) if conditions are not met", "forfeit_early": "Forfeited (not returned) if the tenant leaves before {d}"},
    "hi": {"late": "यदि भुगतान में देरी हो{d}", "early": "यदि किरायेदार {d} से पहले छोड़े/समाप्त करे", "default": "उल्लंघन / चूक होने पर",
           "refund": "खाली करने के {d} के भीतर वापसी योग्य", "regular": "नियमित भुगतान", "start": "शुरुआत में देय", "price": "संपत्ति हस्तांतरण के बदले देय",
           "increase": "जब किराया बढ़ाया जाए", "forfeit": "शर्तें पूरी न होने पर जब्त (वापस नहीं)", "forfeit_early": "{d} से पहले छोड़ने पर जब्त (वापस नहीं)"},
    "mr": {"late": "देयकात उशीर झाल्यास{d}", "early": "भाडेकरूने {d} पूर्वी सोडल्यास/करार संपवल्यास", "default": "उल्लंघन / चूक झाल्यास",
           "refund": "रिकामे केल्यानंतर {d} मध्ये परत मिळण्यास पात्र", "regular": "नियमित देय", "start": "सुरुवातीला देय", "price": "मालमत्ता हस्तांतरणासाठी देय",
           "increase": "भाडे वाढवताना", "forfeit": "अटी पूर्ण न केल्यास जप्त (परत नाही)", "forfeit_early": "{d} पूर्वी सोडल्यास जप्त (परत नाही)"},
}
BEYOND = {"en": " (beyond {d})", "hi": " ({d} के बाद)", "mr": " ({d} नंतर)"}

FREQ_RES = [("month", r"per\s+month|monthly|every\s+month|each\s+month|a\s+month|/\s*month|प्रति\s*माह|प्रतिमाह|मासिक|दरमहा|दर\s*महिना|प्रत्येक\s*महिन"),
            ("year", r"per\s+(?:year|annum)|annual|yearly|p\.a\.|प्रति\s*वर्ष|वार्षिक|दरवर्षी"),
            ("day", r"per\s+day|daily|प्रति\s*दिन|दररोज")]
LATE_RE = re.compile(r"देय\s*तिथि|after\s+the\s+due|due\s+date|तारखेनंतर|तारीख\s*के\s*बाद|delay|late|default|not\s+paid|fail\w*\s+to\s+pay|non-?payment|overdue|विलंब|देरी|उशीर|चूक|न\s*चुका|न\s*भर", re.I)
EARLY_RE = re.compile(r"vacat|terminat|leav|surrender|quit|खाली|छोड़|सोड|संपुष्टात|समाप्त", re.I)
REFUND_RE = re.compile(r"refund|return|वापस|परत", re.I)
FORFEIT_RE = re.compile(r"non-?refundable|forfeit|जब्त|जप्त|वापस\s+नहीं|परत\s+मिळ\w*\s+नाही", re.I)
DUR_RE = C.DURATION_RE
MONEY_NEAR = re.compile(r"(\d+|[A-Za-z]+)[\s-]*months?[’']?\s+(?:rent|licen[cs]e\s+fee)", re.I)
_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}


STRONG_PEN = re.compile(r"penalt|interest|late\s+fee|liquidated|जुर्माना|दंड|ब्याज|व्याज", re.I)


NO_INT = re.compile(r"interest[- ]free|without\s+interest|non-?interest|ब्याज[- ]?(?:रहित|मुक्त)|बिना\s*ब्याज|बिनव्याज\w*|व्याज[- ]?(?:रहित|मुक्त)", re.I)


def _type(s):
    s = NO_INT.sub(" ", s)
    if TYPE_RES[1][1].search(s) and not STRONG_PEN.search(s):  # a deposit sentence that merely mentions delay/forfeiture is still the deposit
        return "deposit"
    for code, rx in TYPE_RES:
        if rx.search(s):
            return code
    return "other"


def _freq(s, code):
    for f, rx in FREQ_RES:
        if re.search(rx, s, re.I):
            return f
    return "once" if code in ("deposit", "price", "brokerage", "stamp", "advance") else ("each" if code == "penalty" else None)


def _durations(s):
    return C.extract_entities(s)["durations"]


def _condition(s, code, durs, lang):
    c = COND[lang]
    if code == "deposit" and FORFEIT_RE.search(s):
        if EARLY_RE.search(s) and durs:
            return c["forfeit_early"].format(d=fmt_dur(durs[-1], lang))
        return c["forfeit"]
    if code == "deposit" and REFUND_RE.search(s) and durs:
        return c["refund"].format(d=fmt_dur(durs[0], lang))
    if code == "escalation":
        return c["increase"]
    if code == "penalty" or LATE_RE.search(s):
        if EARLY_RE.search(s) and not LATE_RE.search(s):
            return c["early"].format(d=fmt_dur(durs[0], lang) if durs else "")
        d = BEYOND[lang].format(d=fmt_dur(durs[0], lang)) if durs else ""
        if LATE_RE.search(s) and re.search(r"forfeit|जब्त|जप्त", s, re.I) and EARLY_RE.search(s) and durs:
            return c["early"].format(d=fmt_dur(durs[0], lang))
        return c["late"].format(d=d) if LATE_RE.search(s) else c["default"]
    if EARLY_RE.search(s) and durs and code in ("deposit", "rent"):
        return c["early"].format(d=fmt_dur(durs[0], lang))
    if code == "price":
        return c["price"]
    return c["start"] if code in ("deposit", "advance", "brokerage", "stamp") else c["regular"]


def extract(doc: dict, lang: str = "en") -> list:
    """doc: {filename, text}. Returns one row per distinct (type, amount, clause)."""
    lang = lang if lang in LABELS else "en"
    rows, seen = [], set()
    sents = sentences(doc.get("text") or "")
    for idx, s in enumerate(sents):
        e = C.extract_entities(s)
        amounts = [a for a in e["amounts"] if a["value"] > 0]
        pcts = e["percentages"]
        mult = MONEY_NEAR.search(s)
        if not (amounts or pcts or mult):
            continue
        code = _type(s)
        if code == "other" and not (amounts or pcts):
            continue
        if code == "other" and not re.search(r"pay|charge|fee|cost|amount|रक्कम|राशि|शुल्क|देय|भर", s, re.I):
            continue
        nxt = sents[idx + 1] if idx + 1 < len(sents) else ""
        if code == "deposit" and nxt and not C.extract_entities(nxt)["amounts"] and re.search(r"deposit|refund|forfeit|non-?refund|जब्त|जप्त|वापस|परत|अनामत", nxt, re.I):
            s = s + " " + nxt  # the refund / forfeiture condition often sits in the next sentence
        durs = _durations(s)
        s_cond = NO_INT.sub(" ", s)
        parts = [fmt_amt(a, lang) for a in amounts[:3]]
        parts += [f"{p:g}%" for p in pcts[:2]]
        if mult and not amounts:
            n = mult.group(1).lower()
            n = int(n) if n.isdigit() else _NUM.get(n)
            if n:
                parts.append({"en": f"{n} months' rent", "hi": f"{n} माह का किराया", "mr": f"{n} महिन्यांचे भाडे"}[lang])
        if not parts:
            continue
        freq = _freq(s, code)
        # a percentage is useless without its period: "5% per month"
        amt = " + ".join(dict.fromkeys(parts))
        key = (code, amt, s[:80])
        if key in seen:
            continue
        seen.add(key)
        pg, para = locate(doc, s)
        rows.append({"doc": doc["filename"], "type": code, "type_label": LABELS[lang][code], "amount": amt,
                     "frequency": FREQ[lang].get(freq, "") if freq else "", "condition": _condition(s_cond, code, durs, lang),
                     "clause": re.sub(r"\s+", " ", s).strip()[:320], "page": pg})
    order = {c: i for i, (c, _) in enumerate([("rent", 0), ("escalation", 0), ("deposit", 0), ("advance", 0), ("maintenance", 0), ("utilities", 0),
                                                 ("price", 0), ("brokerage", 0), ("stamp", 0), ("penalty", 0), ("other", 0)])}
    rows.sort(key=lambda r: order.get(r["type"], 99))
    return rows
