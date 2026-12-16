"""Module 1 - Document classification.

Baseline: TF-IDF + LinearSVC, trained at first start on a synthetic, templated
corpus (see training_data.py) and cached on disk. A keyword-rule prior is
blended in so short / noisy OCR text still classifies sensibly.

To upgrade to a transformer classifier, replace `_predict_ml` and retrain on
real labelled documents; the public `classify()` contract stays the same.
"""
import math
import pickle
import re
import threading

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

from ..config import MODEL_DIR
from .training_data import DOC_TYPES, build_corpus

_MODEL_PATH = MODEL_DIR / "doc_classifier_v3.pkl"
_lock = threading.Lock()
_model = None

KEYWORDS = {
    "sale_deed": ["sale deed", "vendor", "vendee", "purchaser", "absolute sale", "sale consideration", "conveyance"],
    "rental_agreement": ["rental agreement", "monthly rent", "tenant", "landlord", "leave and license", "licensor", "licensee"],
    "lease_agreement": ["lease deed", "lease agreement", "lessor", "lessee", "demise", "lease term", "lease rent"],
    "property_tax_receipt": ["property tax", "tax receipt", "assessment year", "municipal", "tax paid", "ward"],
    "encumbrance_certificate": ["encumbrance certificate", "encumbrance", "sub-registrar", "no encumbrance", "nil encumbrance"],
    "power_of_attorney": ["power of attorney", "attorney", "principal", "constituted attorney", "hereby appoint", "agent"],
    "ownership_record": ["7/12", "satbara", "property card", "record of rights", "khata", "mutation", "ferfar", "khasra", "patta"],
}
LABELS = {
    "sale_deed": "Sale deed",
    "rental_agreement": "Rental agreement",
    "lease_agreement": "Lease agreement",
    "property_tax_receipt": "Property tax receipt",
    "encumbrance_certificate": "Encumbrance certificate",
    "power_of_attorney": "Power of attorney",
    "ownership_record": "Property ownership record",
    "unknown": "Unrecognised document",
}


def _train():
    texts, labels = build_corpus()
    pipe = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1, lowercase=True, token_pattern=r"(?u)[\w\u0900-\u097F]{2,}"),
        LinearSVC(C=1.0),
    )
    pipe.fit(texts, labels)
    with open(_MODEL_PATH, "wb") as f:
        pickle.dump(pipe, f)
    return pipe


def get_model():
    global _model
    with _lock:
        if _model is None:
            if _MODEL_PATH.exists():
                try:
                    with open(_MODEL_PATH, "rb") as f:
                        _model = pickle.load(f)
                except Exception:
                    _model = _train()
            else:
                _model = _train()
    return _model


for _k, _v in {'sale_deed': ['विक्रय विलेख', 'खरेदीखत', 'विक्रेता', 'क्रेता', 'खरेदीदार', 'प्रतिफल', 'मोबदला'], 'rental_agreement': ['किराया अनुबंध', 'भाडेकरार', 'किरायेदार', 'भाडेकरू', 'मकान मालिक', 'घरमालक'], 'lease_agreement': ['पट्टादाता', 'पट्टेदार', 'पट्टा विलेख', 'पट्टा करार', 'लीज डीड'], 'property_tax_receipt': ['संपत्ति कर', 'मिळकत कर', 'कर रसीद', 'कर पावती', 'निर्धारण वर्ष'], 'encumbrance_certificate': ['भार प्रमाणपत्र', 'बोजा प्रमाणपत्र', 'भारमुक्त'], 'power_of_attorney': ['मुखत्यारनामा', 'मुखत्यारपत्र', 'पावर ऑफ अटॉर्नी', 'पॉवर ऑफ अटॉर्नी', 'अटॉर्नी'], 'ownership_record': ['सात बारा', 'उतारा', 'फेरफार', 'खसरा', 'खतौनी', 'अधिकार अभिलेख']}.items():
    KEYWORDS[_k].extend(_v)


def _rule_scores(text: str):
    t = text.lower()
    scores = {}
    for k, words in KEYWORDS.items():
        hits = sum(1 for w in words if w in t)
        scores[k] = hits / len(words)
    return scores


def _softmax(x, temp=1.0):
    x = np.asarray(x) / temp
    e = np.exp(x - x.max())
    return e / e.sum()


def classify(text: str) -> dict:
    sample = text[:12000]
    if len(sample.strip()) < 20:
        return {"type": "unknown", "label": LABELS["unknown"], "confidence": 0.0, "scores": {}}
    model = get_model()
    dec = model.decision_function([sample])[0]
    classes = list(model.classes_)
    ml = _softmax(dec, temp=0.35)
    rules = _rule_scores(sample)
    rule_vec = np.array([rules.get(c, 0.0) for c in classes])
    blended = 0.65 * ml + 0.35 * (rule_vec / rule_vec.sum() if rule_vec.sum() > 0 else ml)
    idx = int(np.argmax(blended))
    conf = float(blended[idx])
    best = classes[idx]
    if max(rules.values()) == 0 and conf < 0.45:
        best, conf = "unknown", conf
    scores = {c: round(float(s), 3) for c, s in zip(classes, blended)}
    return {"type": best, "label": LABELS.get(best, best), "confidence": round(conf, 3), "scores": scores}


__all__ = ["classify", "get_model", "LABELS", "DOC_TYPES"]
