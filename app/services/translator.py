"""Module 4 - Multilingual legal explainer (English / Hindi / Marathi).

Default engine: curated, category-aware plain-language templates that are
filled with the clause's own figures (amounts, durations, dates). Works fully
offline and never invents facts.

Optional engine: if GEMINI_API_KEY / GROQ_API_KEY are set (Gemini first, Groq as fallback), clauses are explained by an LLM
(grounded on the clause text) and fall back to templates on any failure.
"""
import json
import re

import httpx

from . import llm as llm_chain

LANGS = {"en": "English", "hi": "हिन्दी", "mr": "मराठी"}

T = {
    "payment": (
        "This clause is about payments. You must pay the stated amounts on time; delays may have consequences.",
        "यह खंड भुगतान के बारे में है। बताई गई राशि समय पर चुकाना आपकी ज़िम्मेदारी है; देरी होने पर परिणाम हो सकते हैं।",
        "हे कलम पेमेंटबद्दल आहे. ठरलेली रक्कम वेळेवर भरणे ही तुमची जबाबदारी आहे; उशीर झाल्यास परिणाम होऊ शकतात."),
    "deposit": (
        "This clause is about the security deposit. Check when and under what conditions it will be returned to you.",
        "यह खंड सिक्योरिटी डिपॉज़िट (जमानत राशि) के बारे में है। देखें कि यह राशि कब और किन शर्तों पर वापस मिलेगी।",
        "हे कलम सिक्युरिटी डिपॉझिट (अनामत रक्कम) बद्दल आहे. ही रक्कम कधी आणि कोणत्या अटींवर परत मिळेल ते तपासा."),
    "term": (
        "This clause sets the duration of the agreement: when it starts and how long it lasts.",
        "यह खंड समझौते की अवधि बताता है — यह कब शुरू होता है और कितने समय तक चलेगा।",
        "हे कलम कराराचा कालावधी सांगते — तो कधी सुरू होतो आणि किती काळ चालतो."),
    "termination": (
        "This clause explains how and when the agreement can be ended, and how much notice is needed.",
        "यह खंड बताता है कि समझौता कैसे और कब समाप्त किया जा सकता है, और इसके लिए कितने समय का नोटिस देना होगा।",
        "हे कलम करार कसा आणि केव्हा संपवता येईल आणि त्यासाठी किती कालावधीची नोटीस द्यावी लागेल हे सांगते."),
    "penalty": (
        "This clause describes penalties or damages if the terms are broken. Read the amounts and conditions carefully.",
        "यह खंड शर्तें तोड़ने पर लगने वाले जुर्माने या हर्जाने के बारे में है। राशि और शर्तें ध्यान से पढ़ें।",
        "हे कलम अटींचे उल्लंघन केल्यास लागणारा दंड किंवा नुकसानभरपाई याबद्दल आहे. रक्कम आणि अटी काळजीपूर्वक वाचा."),
    "indemnity": (
        "If certain claims or losses arise because of your actions, you may have to compensate the other party (for example, the property owner).",
        "यदि आपके कार्यों के कारण कोई दावा या नुकसान होता है, तो आपको दूसरे पक्ष (जैसे संपत्ति के मालिक) को उसकी भरपाई करनी पड़ सकती है।",
        "तुमच्या कृतीमुळे एखादा दावा किंवा नुकसान झाल्यास, तुम्हाला दुसऱ्या पक्षाला (उदा. मालमत्तेच्या मालकाला) त्याची भरपाई करावी लागू शकते."),
    "title_warranty": (
        "This clause is about ownership (title): what the seller or owner does or does not promise about dues, mortgages or disputes on the property.",
        "यह खंड संपत्ति के स्वामित्व (टाइटल) के बारे में है — इसमें बताया गया है कि संपत्ति पर बकाया, गिरवी या विवाद के बारे में विक्रेता/मालिक क्या आश्वासन देता है (या नहीं देता)।",
        "हे कलम मालमत्तेच्या मालकीहक्कासंबंधी (टायटल) आहे — मालमत्तेवरील बोजा, गहाण किंवा वादाबद्दल विक्रेता/मालक काय हमी देतो (किंवा देत नाही) हे यात आहे."),
    "possession": (
        "This clause covers when and how possession of the property is handed over or returned.",
        "यह खंड संपत्ति का कब्ज़ा कब और कैसे सौंपा या वापस किया जाएगा, इसके बारे में है।",
        "हे कलम मालमत्तेचा ताबा कधी आणि कसा दिला किंवा परत केला जाईल याबद्दल आहे."),
    "maintenance": (
        "This clause decides who pays for maintenance, repairs and utilities such as electricity and water.",
        "यह खंड रखरखाव, मरम्मत और बिजली-पानी जैसे खर्चों की ज़िम्मेदारी तय करता है।",
        "हे कलम देखभाल, दुरुस्ती आणि वीज-पाणी यांसारख्या खर्चांची जबाबदारी कोणाची हे ठरवते."),
    "use_restriction": (
        "This clause restricts how the property may be used, for example residential use only, or no alterations.",
        "यह खंड संपत्ति के उपयोग पर रोक या शर्तें बताता है, जैसे केवल आवासीय उपयोग या बदलाव की मनाही।",
        "हे कलम मालमत्तेच्या वापरावरील बंधने सांगते, उदा. फक्त निवासी वापर किंवा बदल करण्यास मनाई."),
    "transfer_sublet": (
        "This clause says whether you may sublet the property or transfer your rights to someone else.",
        "यह खंड बताता है कि क्या आप संपत्ति किसी और को किराये पर दे सकते हैं या अधिकार हस्तांतरित कर सकते हैं।",
        "हे कलम तुम्ही मालमत्ता दुसऱ्याला भाड्याने देऊ शकता का किंवा हक्क हस्तांतरित करू शकता का हे सांगते."),
    "registration_stamp": (
        "This clause is about stamp duty and registration, which may be needed for the document to be legally effective.",
        "यह खंड स्टांप ड्यूटी और रजिस्ट्रेशन के बारे में है, जो दस्तावेज़ को क़ानूनी मान्यता देने के लिए ज़रूरी हो सकते हैं।",
        "हे कलम मुद्रांक शुल्क (स्टॅम्प ड्युटी) आणि नोंदणीबद्दल आहे, जे दस्तऐवजाला कायदेशीर मान्यता मिळण्यासाठी आवश्यक असू शकते."),
    "renewal_escalation": (
        "This clause sets the rules for renewing the agreement and for increases in rent or other amounts.",
        "यह खंड समझौते के नवीनीकरण और किराये/राशि में वृद्धि के नियम बताता है।",
        "हे कलम कराराचे नूतनीकरण आणि भाडे/रकमेतील वाढीचे नियम सांगते."),
    "dispute": (
        "This clause says how disputes will be handled (for example arbitration or which court has jurisdiction).",
        "यह खंड विवाद होने पर क्या प्रक्रिया होगी (मध्यस्थता या कौन-सी अदालत) यह बताता है।",
        "हे कलम वाद झाल्यास कोणती प्रक्रिया (लवाद किंवा कोणते न्यायालय) असेल हे सांगते."),
    "authority": (
        "This clause lists the actions one person is authorised to do on behalf of another.",
        "यह खंड बताता है कि आपकी ओर से कौन-से काम करने का अधिकार किसी अन्य व्यक्ति को दिया गया है।",
        "हे कलम तुमच्या वतीने कोणती कामे करण्याचा अधिकार दुसऱ्या व्यक्तीला दिला आहे हे सांगते."),
    "general": (
        "This is a general term. Read it carefully and ask a lawyer if anything is unclear.",
        "यह एक सामान्य शर्त है। इसे ध्यान से पढ़ें और कुछ अस्पष्ट हो तो वकील से पूछें।",
        "ही एक सर्वसाधारण अट आहे. ती काळजीपूर्वक वाचा आणि काही अस्पष्ट असल्यास वकिलाचा सल्ला घ्या."),
}
_IDX = {"en": 0, "hi": 1, "mr": 2}

FIG = {"en": "Key figures", "hi": "मुख्य आँकड़े", "mr": "महत्त्वाचे आकडे"}
WATCH = {"en": "Watch out", "hi": "सावधान", "mr": "सावध रहा"}
OBL = {"en": "This creates a duty (\"shall\"/\"must\").", "hi": "इसमें एक ज़िम्मेदारी तय की गई है।", "mr": "यात एक जबाबदारी निश्चित केली आहे."}
COND = {"en": "It applies only under certain conditions.", "hi": "यह केवल कुछ शर्तों के पूरा होने पर लागू होता है।", "mr": "हे फक्त काही अटी पूर्ण झाल्यावरच लागू होते."}
RISK_CAT = {
    "one_sided": ("One-sided term", "एकतरफ़ा शर्त", "एकतर्फी अट"),
    "refund_restriction": ("Refund restriction", "रिफंड पर रोक", "परताव्यावर निर्बंध"),
    "unusual_penalty": ("Unusual penalty", "असामान्य जुर्माना", "असामान्य दंड"),
    "indemnity": ("Broad indemnity", "व्यापक क्षतिपूर्ति दायित्व", "व्यापक नुकसानभरपाई जबाबदारी"),
    "waiver": ("Waiver of rights", "अधिकारों का त्याग", "हक्कांचा त्याग"),
    "unclear_termination": ("Unclear termination", "अस्पष्ट समाप्ति शर्त", "अस्पष्ट समाप्ती अट"),
    "title_risk": ("Title risk", "स्वामित्व जोखिम", "मालकी हक्काची जोखीम"),
    "lock_in": ("Lock-in period", "लॉक-इन अवधि", "लॉक-इन कालावधी"),
    "irrevocable": ("Broad or irrevocable authority", "व्यापक/अपरिवर्तनीय अधिकार", "व्यापक/अपरिवर्तनीय अधिकार"),
}


def risk_label(cat: str, lang: str) -> str:
    t = RISK_CAT.get(cat)
    return t[_IDX[lang]] if t else cat.replace("_", " ").title()


# ---- figure localisation & figure-aware sentences -------------------------
_NUMW = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30, "sixty": 60, "ninety": 90}
_UNIT = {"day": ("day", "दिन", "दिवस"), "week": ("week", "सप्ताह", "आठवडे"), "month": ("month", "माह", "महिने"),
         "year": ("year", "वर्ष", "वर्षे")}
_MON = {m: i + 1 for i, m in enumerate("january february march april may june july august september october november december".split())}
_MON_L = {"hi": "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split(),
          "mr": "जानेवारी फेब्रुवारी मार्च एप्रिल मे जून जुलै ऑगस्ट सप्टेंबर ऑक्टोबर नोव्हेंबर डिसेंबर".split()}
_DUR_RE = re.compile(r"(\d+|[A-Za-z]+)[\s-]+(day|week|month|year)s?", re.I)


def _dur(raw: str, lang: str):
    m = _DUR_RE.search(raw)
    if not m:
        return None
    w = m.group(1).lower()
    n = int(w) if w.isdigit() else _NUMW.get(w)
    if n is None:
        return None
    u = m.group(2).lower()
    if lang == "en":
        return f"{n} {u}{'s' if n != 1 else ''}"
    uu = _UNIT[u][1 if lang == "hi" else 2]
    if lang == "mr" and n == 1:
        uu = {"day": "दिवस", "week": "आठवडा", "month": "महिना", "year": "वर्ष"}[u]
    if lang == "hi" and n == 1 and u == "week":
        uu = "सप्ताह"
    return f"{n} {uu}"


def _fig(raw: str, lang: str) -> str:
    if lang == "en":
        return raw
    d = _dur(raw, lang)
    if d and not re.search(r"Rs|₹|INR|%", raw):
        return d
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+day\s+of\s+([A-Za-z]+)\s+(\d{4})", raw)
    if m and m.group(2).lower() in _MON:
        return f"{m.group(1)} {_MON_L[lang][_MON[m.group(2).lower()] - 1]} {m.group(3)}"
    m = re.search(r"(?:Rs\.?|INR|₹)\s*([\d,]+(?:\.\d+)?)", raw, re.I)
    if m:
        return "₹" + m.group(1)
    return raw


def _first(figs_raw: dict, key: str, lang: str):
    v = figs_raw.get(key) or []
    return _fig(v[0], lang) if v else None


# category -> figure-aware extra sentence (uses {amt} {dur} {pct})
FACT = {
    "payment": {"amt": ("The amount mentioned is {amt}.", "इसमें बताई गई रकम {amt} है।", "यात नमूद केलेली रक्कम {amt} आहे."),
                "pct": ("A charge of {pct} is mentioned for late or extra payment.", "देरी या अतिरिक्त भुगतान पर {pct} का शुल्क बताया गया है।", "उशीर किंवा जादा देयकावर {pct} शुल्क नमूद आहे.")},
    "deposit": {"amt": ("The deposit amount is {amt}.", "जमा (डिपॉज़िट) राशि {amt} है।", "अनामत रक्कम {amt} आहे."),
                "dur": ("A period of {dur} is mentioned in connection with the deposit.", "डिपॉज़िट के संबंध में {dur} की अवधि बताई गई है।", "अनामत रकमेच्या संदर्भात {dur} कालावधी नमूद आहे.")},
    "term": {"dur": ("The agreement runs for {dur}.", "यह समझौता {dur} के लिए है।", "हा करार {dur} साठी आहे.")},
    "termination": {"dur": ("The notice or time period mentioned is {dur}.", "बताई गई नोटिस/समय अवधि {dur} है।", "नमूद केलेली नोटीस/कालावधी {dur} आहे.")},
    "renewal_escalation": {"pct": ("The increase mentioned is {pct}.", "बताई गई बढ़ोतरी {pct} है।", "नमूद केलेली वाढ {pct} आहे."),
                           "amt": ("The revised amount mentioned is {amt}.", "बताई गई संशोधित रकम {amt} है।", "नमूद केलेली सुधारित रक्कम {amt} आहे.")},
    "maintenance": {"amt": ("The maintenance amount is {amt}.", "रखरखाव की रकम {amt} है।", "देखभाल खर्चाची रक्कम {amt} आहे.")},
    "penalty": {"pct": ("The penalty mentioned is {pct}.", "बताया गया जुर्माना/दंड {pct} है।", "नमूद केलेला दंड {pct} आहे."),
                "amt": ("The penalty amount mentioned is {amt}.", "बताई गई दंड राशि {amt} है।", "नमूद केलेली दंडाची रक्कम {amt} आहे.")},
}


def _facts(clause: dict, lang: str):
    e = clause["entities"]
    i = _IDX[lang]
    vals = {"amt": _first(e, "amounts", lang), "pct": _first(e, "percentages", lang), "dur": _first(e, "durations", lang)}
    out = []
    for k, tpl in FACT.get(clause["category"], {}).items():
        if vals.get(k):
            out.append(tpl[i].format(**vals))
    if clause.get("has_penalty") and clause["category"] != "penalty" and not out:
        pass
    return out


def _template(clause: dict, lang: str, risks: list) -> dict:
    i = _IDX[lang]
    base = T.get(clause["category"], T["general"])[i]
    figs = []
    e = clause["entities"]
    for k in ("amounts", "percentages", "durations", "dates"):
        figs.extend(e.get(k, []))
    parts = [base] + _facts(clause, lang)
    if clause["is_obligation"]:
        parts.append(OBL[lang])
    if clause["is_conditional"]:
        parts.append(COND[lang])
    out = {"simple": " ".join(parts), "key_figures": [_fig(f, lang) for f in figs[:8]], "figures_label": FIG[lang]}
    if risks:
        out["watch_out"] = f"{WATCH[lang]}: " + "; ".join(sorted({risk_label(r['category'], lang) for r in risks}))
    return out


def _llm_batch(clauses: list, lang: str):
    """Returns ({clause_id: text}, provider) or (None, None) on any failure."""
    if not llm_chain.available():
        return None, None
    name = {"en": "simple English", "hi": "simple Hindi (Devanagari)", "mr": "simple Marathi (Devanagari)"}[lang]
    payload = [{"id": c["id"], "clause": c["text"][:1200]} for c in clauses[:40]]
    prompt = (
        f"Explain each property-document clause below in {name} for a layperson in 1-2 sentences. "
        "Use only what the clause says; do not add facts or legal advice. Keep amounts and dates exact. "
        'Return ONLY a JSON object mapping each id (as string) to its explanation.\n\n' + json.dumps(payload, ensure_ascii=False)
    )
    txt, prov = llm_chain.generate(prompt, 4000, json_mode=True)
    if not txt:
        return None, None
    try:
        m = re.search(r"\{.*\}", txt, re.S)
        return {int(k): str(v) for k, v in json.loads(m.group(0)).items()}, prov
    except Exception:
        return None, None


def explain_clauses(clauses: list, risks: list, lang: str = "en") -> list:
    lang = lang if lang in LANGS else "en"
    by_clause = {}
    for r in risks:
        by_clause.setdefault(r["clause_id"], []).append(r)
    llm, prov = _llm_batch(clauses, lang)
    out = []
    for c in clauses:
        ex = _template(c, lang, by_clause.get(c["id"], []))
        if llm and llm.get(c["id"]):
            ex["simple"] = llm[c["id"]]
            ex["engine"] = prov
        else:
            ex["engine"] = "template"
        out.append({"clause_id": c["id"], "category": c["category"], "original": c["text"], **ex})
    return out
