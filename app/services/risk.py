"""Module 3 - Hidden risk detection.

Three layers:
 1. Explainable rule library (one-sided terms, refund limits, penalties ...).
 2. Numeric anomaly checks (penalty / interest rates, deposit sizes, lock-ins).
 3. Semantic prototype similarity (TF-IDF cosine vs. known risky phrasings),
    which catches paraphrases the regexes miss.
Plus document-level checks for missing obligations and contradictions.

All output is a SCREENING INDICATOR, not a legal conclusion.
"""
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DISCLAIMER = ("Risk labels are automated screening indicators, not legal advice or a legal "
              "conclusion. Have a qualified property lawyer review before you sign.")

RULES = [
    ("R01", "one_sided", "high", "One-sided termination right",
     r"(?:lessor|landlord|licensor|owner|vendor|seller)[^.]{0,60}(?:may|can|shall be entitled to)\s+(?:terminate|evict|cancel|revoke)[^.]{0,80}(?:at\s+any\s+time|without\s+(?:any\s+)?(?:notice|reason|cause)|sole\s+discretion)",
     "Only one party can end the agreement, and without notice or reason.",
     "Ask for mutual termination rights with a written notice period (e.g. 30-60 days)."),
    ("R02", "one_sided", "medium", "Sole-discretion clause",
     r"(?:sole|absolute)\s+(?:and\s+absolute\s+)?discretion|without\s+assigning\s+any\s+reason",
     "One party can decide alone and does not need to justify the decision.",
     "Request objective criteria or a reasonableness standard."),
    ("R03", "refund_restriction", "high", "Deposit or payment is non-refundable / forfeitable",
     r"non[-\s]?refundable|shall\s+not\s+be\s+(?:refunded|returned)|forfeit(?:ed|s|ure)?[^.]{0,60}(?:deposit|advance|amount|consideration|rent)|deposit[^.]{0,60}forfeit",
     "Money you pay may be kept entirely by the other party.",
     "Limit deductions to proven damages/arrears and add a refund timeline."),
    ("R04", "unusual_penalty", "high", "Heavy penalty / liquidated damages",
     r"liquidated\s+damages|penalt(?:y|ies)\s+(?:of|equal|equivalent)|(?:double|twice|triple|three\s+times)\s+(?:the\s+)?(?:rent|amount|consideration)",
     "A large fixed penalty may apply on breach.",
     "Penalties should be proportionate; under Indian law courts award only reasonable compensation (Contract Act s.74)."),
    ("R05", "indemnity", "medium", "Broad indemnity",
     r"indemnif\w+[^.]{0,120}(?:all|any)\s+(?:claims?|losses|liabilit\w+|damages)|(?:all|any)\s+claims?[^.]{0,40}whatsoever",
     "You may have to compensate the other party for a very wide range of claims.",
     "Limit indemnity to losses directly caused by your breach or negligence."),
    ("R06", "waiver", "high", "Waiver of legal rights",
     r"waive[sd]?\s+(?:all|any|his|her|their)\s+(?:rights?|claims?|remed\w+)|no\s+right\s+to\s+(?:challenge|claim|dispute|object)",
     "You may be giving up rights you would normally have.",
     "Do not accept blanket waivers; strike or narrow this clause."),
    ("R07", "one_sided", "medium", "Unilateral rent / price change",
     r"(?:increase|enhance|revise)\s+(?:the\s+)?(?:rent|license\s+fee|licence\s+fee|price|consideration)[^.]{0,60}(?:at\s+any\s+time|any\s+time|from\s+time\s+to\s+time|as\s+he\s+deems|as\s+it\s+deems|sole)",
     "The amount you pay can be raised without your agreement.",
     "Fix a pre-agreed annual escalation percentage instead."),
    ("R08", "unclear_termination", "medium", "Vague termination wording",
     r"(?:terminate|vacate|determine)(?![^.]{0,200}(?:fail|default|non-?payment|unlawful|breach))[^.]{0,80}(?:reasonable\s+(?:time|notice)|short\s+notice|immediately|forthwith)",
     "Termination timing is vague or immediate.",
     "Define a specific number of days of written notice."),
    ("R09", "unusual_penalty", "medium", "Default interest / late fee stated",
     r"(?:interest|late\s+fee|penalty)[^.]{0,60}(?:per\s+(?:day|week|month)|p\.?m\.?|daily)",
     "Interest or late fee accrues at short intervals, which compounds quickly.",
     "Check the effective annual rate and cap the total."),
    ("R10", "title_risk", "high", "Title sold 'as is' / no title warranty",
     r"as\s+is\s+where\s+is|without\s+(?:any\s+)?(?:warrant\w+|guarantee)\s+(?:of|as\s+to)\s+title|purchaser\s+(?:shall|has\s+to)\s+(?:satisfy|verify)[^.]{0,40}title",
     "The seller may be disclaiming responsibility for clear ownership.",
     "Insist on a title warranty and an indemnity for title defects."),
    ("R11", "one_sided", "medium", "Landlord entry without notice",
     r"(?:enter|inspect|access)[^.]{0,60}(?:at\s+any\s+time|without\s+(?:prior\s+)?notice)",
     "The owner may enter the property at any time.",
     "Require reasonable prior notice (e.g. 24 hours) except emergencies."),
    ("R12", "lock_in", "medium", "Long lock-in period",
     r"lock[-\s]?in\s+period\s+of\s+(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s+(?:months?|years?)",
     "You may have to keep paying even if you leave early.",
     "Negotiate a shorter lock-in or a lower exit penalty."),
    ("R13", "irrevocable", "high", "Irrevocable / unlimited authority",
     r"irrevocabl\w+|unlimited\s+(?:power|authority)|all\s+acts\s+(?:and\s+deeds\s+)?whatsoever",
     "A power of attorney with broad or irrevocable authority is risky for the person granting it.",
     "Restrict powers to listed acts and a time limit; verify legal effect with a lawyer."),
    ("R14", "unusual_penalty", "medium", "Transfer-restriction penalty",
     r"(?:sublet|assign|transfer)[^.]{0,80}(?:penalt|forfeit|terminate\s+immediately)",
     "Breaking a transfer restriction triggers severe consequences.",
     "Ensure consequences are proportionate and a cure period is given."),
    ("D01", "one_sided", "high", "One-sided termination right",
     r"(?:बिना|बगैर|शिवाय|बिनाअ?)[^।.\n]{0,30}(?:सूचना|नोटिस|नोटीस)[^।.]{0,80}(?:समाप्त|रद्द|संपुष्टात|खाली|कभी\s*भी)|(?:कभी\s*भी|कोणत्याही\s*वेळी)[^।.]{0,60}(?:बिना|शिवाय)[^।.]{0,30}(?:सूचना|नोटिस|नोटीस)",
     "Only one party can end the agreement, and without notice.",
     "Ask for mutual termination rights with a written notice period (e.g. 30-60 days)."),
    ("D02", "refund_restriction", "high", "Deposit or payment is non-refundable / forfeitable",
     r"(?:वापस|लौटाई|लौटाया|परत)\s*(?:नहीं|न)\s*(?:की\s*जाएगी|किया\s*जाएगा|होगी|केली\s*जाणार|मिळणार)|परत\s*मिळणार\s*नाही|वापसी\s*योग्य\s*नहीं|(?:जमा|अनामत|जमानत|रक्कम)[^।.]{0,40}(?:जब्त|जप्त)|(?:जब्त|जप्त)[^।.]{0,40}(?:जमा|अनामत|जमानत)",
     "Money you pay may be kept entirely by the other party.",
     "Limit deductions to proven damages/arrears and add a refund timeline."),
    ("D03", "waiver", "high", "Waiver of legal rights",
     r"(?:सभी|समस्त|सर्व)\s*(?:अधिकार|हक्क)[^।.]{0,40}(?:त्याग|छोड|सोड)|(?:दावा|आक्षेप|वाद)[^।.]{0,30}(?:करने\s*का\s*अधिकार\s*नहीं|करण्याचा\s*अधिकार\s*राहणार\s*नाही)",
     "You may be giving up rights you would normally have.",
     "Do not accept blanket waivers; strike or narrow this clause."),
    ("D04", "unusual_penalty", "high", "Heavy penalty / multiplied amount",
     r"(?:दुगुना|दोगुना|तिगुना|दुप्पट|तिप्पट|चौपट)",
     "A large multiple of the amount may be payable on breach.",
     "Penalties should be proportionate; under Indian law courts award only reasonable compensation (Contract Act s.74)."),
    ("D05", "indemnity", "medium", "Broad indemnity",
     r"(?:सभी|समस्त|सर्व)\s*(?:दावों|दाव्यां|हानि|नुकसान)[^।.]{0,60}(?:क्षतिपूर्ति|भरपाई|भरून)",
     "You may have to compensate the other party for a very wide range of claims.",
     "Limit indemnity to losses directly caused by your breach or negligence."),
    ("D06", "unusual_penalty", "medium", "Default interest / late fee stated",
     r"(?:ब्याज|व्याज)[^।.]{0,70}(?:प्रति\s*माह|प्रतिमाह|दरमहा|प्रति\s*महिना|प्रति\s*दिन|दररोज)|(?:प्रति\s*माह|प्रतिमाह|दरमहा|प्रति\s*महिना)[^।.]{0,40}(?:ब्याज|व्याज)",
     "Interest or late fee accrues at short intervals, which compounds quickly.",
     "Check the effective annual rate and cap the total."),
    ("D07", "lock_in", "medium", "Lock-in with payment of remaining rent",
     r"लॉक-?इन[^।.]{0,220}(?:किराया\s*देना|किराया\s*देगा|भाडे\s*द्यावे|भाडे\s*भरावे|दंड|जुर्माना)",
     "You may have to keep paying even if you leave early.",
     "Negotiate a shorter lock-in or a lower exit penalty."),
    ("D08", "one_sided", "medium", "Unilateral rent / price change",
     r"(?:किराया|भाडे)[^।.]{0,40}(?:कभी\s*भी|कोणत्याही\s*वेळी)[^।.]{0,40}(?:बढ़ा|वाढव)|(?:कभी\s*भी|कोणत्याही\s*वेळी)[^।.]{0,40}(?:किराया|भाडे)[^।.]{0,30}(?:बढ़ा|वाढव)",
     "The amount you pay can be raised without your agreement.",
     "Fix a pre-agreed annual escalation percentage instead."),
    ("D09", "one_sided", "medium", "Entry without notice",
     r"(?:कभी\s*भी|कोणत्याही\s*वेळी)[^।.]{0,60}(?:निरीक्षण|प्रवेश|पाहणी)|(?:बिना|शिवाय)[^।.]{0,20}(?:सूचना|नोटिस)[^।.]{0,40}(?:निरीक्षण|प्रवेश|पाहणी)",
     "The owner may enter the property at any time.",
     "Require reasonable prior notice (e.g. 24 hours) except emergencies."),
    ("R12b", "lock_in", "medium", "Lock-in with payment of remaining rent",
     r"lock[-\s]?in[^.]{0,220}(?:shall\s+pay|pay\s+rent|penalt|forfeit)",
     "You may have to keep paying even if you leave early.",
     "Negotiate a shorter lock-in or a lower exit penalty."),
]
_COMPILED = [(rid, cat, sev, title, re.compile(rx, re.I), why, fix) for rid, cat, sev, title, rx, why, fix in RULES]

PROTOTYPES = [
    ("one_sided", "the owner can terminate the agreement at any time without giving notice to the tenant"),
    ("refund_restriction", "the security deposit will not be returned to the tenant under any circumstances"),
    ("unusual_penalty", "the tenant must pay a heavy penalty equal to several months rent if the agreement is ended early"),
    ("waiver", "the buyer gives up all rights to complain or take legal action against the seller"),
    ("indemnity", "the lessee will compensate the lessor for any and all losses and claims of any kind"),
    ("title_risk", "the property is sold as it is and the seller gives no assurance about ownership"),
    ("one_sided", "the landlord may change the rent whenever he wishes"),
]
_vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english").fit([p[1] for p in PROTOTYPES])
_proto_m = _vec.transform([p[1] for p in PROTOTYPES])

EXPECTED = {
    "rental_agreement": [
        ("deposit", "Security deposit amount and refund conditions", r"deposit|जमा|जमानत|अनामत"),
        ("termination", "Termination / notice period", r"notice|terminat|समाप्त|नोटिस|नोटीस|सूचना"),
        ("maintenance", "Who pays maintenance, utilities and repairs", r"maintenance|repair|electricity|utilit|रखरखाव|देखभाल|मरम्मत|दुरुस्ती|बिजली|वीज"),
        ("term", "Agreement duration / start date", r"period|term|month|commenc|अवधि|कालावधी|माह|महिन"),
    ],
    "lease_agreement": [
        ("term", "Lease term", r"term|period|years|अवधि|कालावधी|वर्ष"),
        ("payment", "Lease rent / premium", r"rent|premium|किराया|भाडे|पट्टा"),
        ("transfer_sublet", "Assignment / subletting terms", r"assign|sublet|sub-let|उप-?किराये|उपभाड्याने|हस्तांतर"),
        ("termination", "Termination / forfeiture conditions", r"terminat|forfeit|re-?entry|समाप्त|रद्द|समाप्ती"),
    ],
    "sale_deed": [
        ("title_warranty", "Seller's title warranty / free from encumbrance", r"title|encumbranc|स्वामित्व|मालकी|भार|बोजा"),
        ("possession", "Delivery of possession", r"possession|कब्ज़ा|कब्जा|ताबा"),
        ("payment", "Sale consideration and receipt", r"consideration|paid|प्रतिफल|मोबदला"),
        ("indemnity", "Seller's indemnity for title defects", r"indemnif|defect|क्षतिपूर्ति|नुकसानभरपाई|भरपाई"),
    ],
    "power_of_attorney": [
        ("authority", "Clearly listed powers", r"power|authori|empower|अधिकार|मुखत्यार"),
        ("term", "Validity period or revocation terms", r"revoke|revoc|valid|period|until"),
    ],
}


def _num_flags(clause: dict):
    flags = []
    t = clause["text"].lower()
    for p in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:%|per\s*cent|percent)\s*(?:per\s*(month|day|week)|p\.?m\.?)", t):
        v, per = float(p.group(1)), (p.group(2) or "month")
        annual = v * {"month": 12, "week": 52, "day": 365}.get(per, 12)
        if annual > 24:
            flags.append(("unusual_penalty", "high", "Very high interest / penalty rate",
                          f"Stated rate ({p.group(0)}) works out to roughly {annual:.0f}% per year.",
                          "Negotiate a cap; high default rates may be challenged as penalties."))
    for p in re.finditer(r"(\d+(?:\.\d+)?)\s*%\s*(?:प्रति\s*माह|प्रतिमाह|दरमहा|प्रति\s*महिना)", t):
        annual = float(p.group(1)) * 12
        if annual > 24:
            flags.append(("unusual_penalty", "high", "Very high interest / penalty rate",
                          f"Stated rate ({p.group(0)}) works out to roughly {annual:.0f}% per year.",
                          "Negotiate a cap; high default rates may be challenged as penalties."))
    if re.search(r"deposit|जमा|जमानत|अनामत", t):
        m = re.search(r"(\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve)\s+months?['’]?\s*(?:rent)?", t)
        words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12}
        if m:
            n = int(m.group(1)) if m.group(1).isdigit() else words.get(m.group(1), 0)
            if n >= 6 and re.search(r"deposit|जमा|जमानत|अनामत", t[max(0, m.start() - 60): m.end() + 60]):
                flags.append(("refund_restriction", "medium", "Unusually large deposit",
                              f"Deposit equals about {n} months of rent, higher than the common 2-3 months.",
                              "Negotiate a lower deposit or interest on it."))
    return flags


def _contradictions(clauses):
    out = []
    rents = {}
    notices = {}
    for c in clauses:
        t = c["text"].lower()
        if re.search(r"\b(monthly\s+rent|rent\s+of|license\s+fee|licence\s+fee)\b", t):
            for m in re.finditer(r"(?:rs\.?|inr|₹)\s*(\d[\d,]*)", t):
                rents.setdefault(int(m.group(1).replace(",", "")), []).append(c["id"])
        if "notice" in t:
            for m in re.finditer(r"(\d+|one|two|three|six)\s*(?:\(\d+\)\s*)?(day|month)s?", t):
                notices.setdefault(m.group(0), []).append(c["id"])
    if len(rents) > 1 and len(rents) <= 3:
        ids = sorted({i for v in rents.values() for i in v})
        out.append({"title": "Inconsistent rent amounts", "clauses": ids,
                    "why": f"The document states different rent / fee amounts: {', '.join(f'Rs. {k:,}' for k in rents)}."})
    if len(notices) > 1:
        ids = sorted({i for v in notices.values() for i in v})
        out.append({"title": "Conflicting notice periods", "clauses": ids,
                    "why": f"Different notice periods appear: {', '.join(notices)}."})
    full = " ".join(c["text"].lower() for c in clauses)
    if re.search(r"shall\s+not\s+(?:sub-?let|assign)", full) and re.search(r"may\s+(?:sub-?let|assign)[^.]{0,40}without", full):
        out.append({"title": "Contradictory subletting terms", "clauses": [],
                    "why": "One clause prohibits subletting while another allows it without consent."})
    return out


def analyse_risks(doc_type: str, clauses: list, entities: dict) -> dict:
    items, seen = [], set()

    def add(c, rid, cat, sev, title, why, fix, source):
        key = (c["id"], title)
        if key in seen:
            return
        seen.add(key)
        items.append({"clause_id": c["id"], "clause_text": c["text"], "rule_id": rid, "category": cat,
                      "severity": sev, "title": title, "why": why, "suggestion": fix, "source": source})

    for c in clauses:
        for rid, cat, sev, title, rx, why, fix in _COMPILED:
            if rx.search(c["text"]):
                add(c, rid, cat, sev, title, why, fix, "rule")
        for cat, sev, title, why, fix in _num_flags(c):
            add(c, "N01", cat, sev, title, why, fix, "numeric")
    if clauses:
        m = _vec.transform([c["text"] for c in clauses])
        sims = cosine_similarity(m, _proto_m)
        for i, c in enumerate(clauses):
            j = int(sims[i].argmax())
            if sims[i][j] >= 0.6 and not any(it["clause_id"] == c["id"] for it in items):
                cat = PROTOTYPES[j][0]
                add(c, "S01", cat, "medium", "Semantically similar to a known risky pattern",
                    f"The wording resembles a risky '{cat.replace('_', ' ')}' clause (similarity {sims[i][j]:.2f}).",
                    "Have this clause reviewed and clarified.", "semantic")

    full = " ".join(c["text"] for c in clauses)
    cats = {c["category"] for c in clauses}
    missing = []
    for cat, label, rx in EXPECTED.get(doc_type, []):
        if cat not in cats and not re.search(rx, full, re.I):
            missing.append({"title": f"Possibly missing: {label}", "category": "missing_obligation",
                            "severity": "medium", "why": "This commonly expected term was not detected in the text.",
                            "suggestion": "Check the original document or ask for the clause to be added."})
    if doc_type in ("rental_agreement", "lease_agreement", "sale_deed", "power_of_attorney"):
        if not entities.get("has_stamp_paper") and not entities.get("has_registration"):
            missing.append({"title": "No stamp duty or registration reference found", "category": "missing_obligation",
                            "severity": "high",
                            "why": "Unstamped or unregistered property documents can be inadmissible or ineffective in some cases.",
                            "suggestion": "Confirm e-stamp / registration details with the Sub-Registrar."})
        if not entities.get("has_witness"):
            missing.append({"title": "No witness details found", "category": "missing_obligation", "severity": "low",
                            "why": "Witness names/signatures were not detected.", "suggestion": "Check the signature page."})

    contradictions = _contradictions(clauses)
    w = {"high": 3, "medium": 2, "low": 1}
    score = sum(w[i["severity"]] for i in items) + sum(w[m["severity"]] for m in missing) + 3 * len(contradictions)
    highs = sum(1 for i in items if i["severity"] == "high") + sum(1 for m in missing if m["severity"] == "high")
    overall = "high" if (score >= 10 or highs >= 2) else "medium" if score >= 3 else "low"
    by_cat = {}
    for i in items:
        by_cat[i["category"]] = by_cat.get(i["category"], 0) + 1
    return {"overall": overall, "score": score, "flagged_clauses": items, "missing_obligations": missing,
            "contradictions": contradictions, "by_category": by_cat, "disclaimer": DISCLAIMER}
