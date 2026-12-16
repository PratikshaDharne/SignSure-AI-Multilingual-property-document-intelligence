"""Module 5 - Legal knowledge RAG: embeddings (TF-IDF vectors), vector search,
metadata filtering (jurisdiction / topic) and source citations.

Answers are grounded ONLY in retrieved passages. With an LLM key they are
synthesised from those passages; without one they are extractive.
The bundled knowledge base is a reviewed-by-nobody starter set: replace or
extend app/data/legal_kb.json with counsel-verified content for production.
"""
import json
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ..config import KB_DIR
from . import llm as llm_chain

_kb = json.loads((KB_DIR / "legal_kb.json").read_text(encoding="utf-8"))
ENTRIES = _kb["entries"]
KB_VERSION = _kb["version"]
_docs = [f"{e['title']} {e['law']} {e['section']} {e['topic']} {e['keywords']} {e['text']}" for e in ENTRIES]
_vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
_mat = _vec.fit_transform(_docs)

# Query-side vocabulary bridge so Hindi / Marathi questions reach English passages.
_BRIDGE = {
    "किराया": "rent", "भाडे": "rent", "किरायेदार": "tenant", "भाडेकरू": "tenant", "मकान मालिक": "landlord", "घरमालक": "landlord",
    "रजिस्ट्री": "registration", "रजिस्ट्रेशन": "registration", "नोंदणी": "registration",
    "स्टांप": "stamp duty", "स्टॅम्प": "stamp duty", "मुद्रांक": "stamp duty",
    "जमानत": "security deposit", "डिपॉज़िट": "security deposit", "डिपॉझिट": "security deposit", "अनामत": "security deposit",
    "मालिकाना": "title ownership", "स्वामित्व": "title ownership", "मालकी": "title ownership",
    "पावर ऑफ अटॉर्नी": "power of attorney", "मुखत्यारपत्र": "power of attorney", "कुलमुखत्यार": "power of attorney",
    "नोटिस": "notice", "पट्टा": "lease", "लीज": "lease", "बिक्री": "sale", "खरेदी": "sale", "विक्री": "sale",
    "जुर्माना": "penalty", "दंड": "penalty", "सात बारा": "7/12", "७/१२": "7/12", "सातबारा": "7/12",
    "बिल्डर": "builder RERA", "रेरा": "RERA", "विवाद": "dispute", "वाद": "dispute", "कर्ज": "mortgage encumbrance", "बोजा": "encumbrance",
}

LOCALE = {
    "en": {"none": "I could not find this in the knowledge base. Please consult a qualified property lawyer or the relevant registration office.",
           "intro": "Based on the retrieved legal sources:", "note": "General information only, not legal advice."},
    "hi": {"none": "यह जानकारी ज्ञान-आधार में नहीं मिली। कृपया किसी योग्य संपत्ति वकील या संबंधित पंजीयन कार्यालय से संपर्क करें।",
           "intro": "प्राप्त क़ानूनी स्रोतों के आधार पर (स्रोत अंग्रेज़ी में हैं):", "note": "यह केवल सामान्य जानकारी है, क़ानूनी सलाह नहीं।"},
    "mr": {"none": "ही माहिती ज्ञान-संग्रहात सापडली नाही. कृपया पात्र मालमत्ता वकील किंवा संबंधित नोंदणी कार्यालयाचा सल्ला घ्या.",
           "intro": "मिळालेल्या कायदेशीर स्रोतांच्या आधारे (स्रोत इंग्रजीत आहेत):", "note": "ही फक्त सामान्य माहिती आहे, कायदेशीर सल्ला नाही."},
}


def _expand(q: str) -> str:
    extra = [en for src, en in _BRIDGE.items() if src in q]
    return q + " " + " ".join(extra)


def search(query: str, state: str = None, k: int = 4, min_score: float = 0.08):
    qv = _vec.transform([_expand(query)])
    sims = cosine_similarity(qv, _mat)[0]
    hits = []
    for i, s in enumerate(sims):
        e = ENTRIES[i]
        if state and e["jurisdiction"] not in ("central", state):
            continue
        if s >= min_score:
            hits.append((float(s) + (0.03 if state and e["jurisdiction"] == state else 0), e))
    hits.sort(key=lambda x: -x[0])
    return [{"score": round(s, 3), **{k2: e[k2] for k2 in ("id", "title", "law", "section", "jurisdiction", "text", "source_url")}} for s, e in hits[:k]]


def _llm_answer(question, hits, lang):
    if not llm_chain.available() or not hits:
        return None, None
    ctx = "\n\n".join(f"[{i + 1}] {h['title']} ({h['law']} {h['section']}): {h['text']}" for i, h in enumerate(hits))
    name = {"en": "English", "hi": "Hindi", "mr": "Marathi"}[lang]
    prompt = (f"Answer the question in simple {name} using ONLY the numbered sources. Cite like [1]. "
              f"If the sources do not answer it, say so. No legal advice.\n\nSources:\n{ctx}\n\nQuestion: {question}")
    return llm_chain.generate(prompt, 900)


def answer(question: str, lang: str = "en", state: str = None) -> dict:
    lang = lang if lang in LOCALE else "en"
    hits = search(question, state=state)
    loc = LOCALE[lang]
    if not hits:
        return {"answer": loc["none"], "citations": [], "grounded": False, "note": loc["note"], "kb_version": KB_VERSION}
    llm, prov = _llm_answer(question, hits, lang)
    if llm:
        text, engine = llm, prov
    else:
        top = hits[:3]
        text = loc["intro"] + "\n\n" + "\n\n".join(f"[{i + 1}] {h['title']} — {h['text']}" for i, h in enumerate(top))
        engine = "extractive"
    cites = [{"n": i + 1, "title": h["title"], "law": h["law"], "section": h["section"], "jurisdiction": h["jurisdiction"],
              "source_url": h["source_url"], "score": h["score"]} for i, h in enumerate(hits)]
    return {"answer": text, "citations": cites, "grounded": True, "engine": engine, "note": loc["note"], "kb_version": KB_VERSION}


def context_for(doc_types: list, state: str = None, k_each=2):
    """Relevant legal references for a report, deduplicated."""
    topics = {
        "sale_deed": "sale of immovable property registration stamp duty seller title",
        "rental_agreement": "lease licence registration notice termination security deposit tenancy",
        "lease_agreement": "lease registered instrument term notice forfeiture lessor lessee",
        "power_of_attorney": "power of attorney authority registration death principal",
        "encumbrance_certificate": "encumbrance certificate registered transactions",
        "ownership_record": "7/12 property card mutation record of rights owner survey number",
        "property_tax_receipt": "property tax receipt not proof of ownership",
    }
    seen, out = set(), []
    for t in doc_types:
        for h in search(topics.get(t, t), state=state, k=k_each):
            if h["id"] not in seen:
                seen.add(h["id"])
                out.append(h)
    return out
