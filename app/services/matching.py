"""Fuzzy matching / entity-resolution helpers shared by verification and
consistency checks."""
import re

from rapidfuzz import fuzz

_TITLES = r"\b(?:mr|mrs|ms|shri|smt|sri|dr|late|m/s|sau|kum)\b\.?"
_SQM = {"sqft": 0.092903, "sqfeet": 0.092903, "squarefeet": 0.092903, "sqm": 1.0, "sqmtr": 1.0, "sqmetre": 1.0, "sqmeter": 1.0,
        "sqmetres": 1.0, "sqmeters": 1.0, "squaremeters": 1.0, "squaremetres": 1.0, "squaremeter": 1.0, "squaremetre": 1.0,
        "sqyards": 0.836127, "sqyard": 0.836127, "sqyd": 0.836127, "squareyards": 0.836127, "squareyard": 0.836127,
        "hectare": 10000.0, "hectares": 10000.0, "acre": 4046.86, "acres": 4046.86, "guntha": 101.17, "gunthas": 101.17,
        "are": 100.0, "ares": 100.0,
        "वर्गफीट": 0.092903, "वर्गफुट": 0.092903, "वर्गफिट": 0.092903, "चौरसफूट": 0.092903, "चौरसफुट": 0.092903, "चौफीट": 0.092903,
        "वर्गमीटर": 1.0, "चौरसमीटर": 1.0, "चौमी": 1.0}


def norm_name(n: str) -> str:
    n = n.lower()
    n = re.sub(_TITLES, " ", n)
    n = re.sub(r"[^\wऀ-ॿ ]", " ", n)
    return re.sub(r"\s+", " ", n).strip()


def name_match(a: str, b: str) -> dict:
    na, nb = norm_name(a), norm_name(b)
    if not na or not nb:
        return {"score": 0, "level": "unknown"}
    score = max(fuzz.token_sort_ratio(na, nb), fuzz.token_set_ratio(na, nb) - 8)
    level = "match" if score >= 90 else "possible" if score >= 75 else "mismatch"
    return {"score": round(score, 1), "level": level}


def best_name_match(name: str, candidates: list) -> dict:
    best = {"score": 0, "level": "mismatch", "candidate": None}
    for c in candidates:
        m = name_match(name, c)
        if m["score"] > best["score"]:
            best = {**m, "candidate": c}
    return best


def norm_survey(s: str) -> str:
    return re.sub(r"[\s\-]+", "/", s.strip().lower()).strip("/")


def area_sqm(a: dict):
    unit = re.sub(r"[\s.]", "", a["unit"].lower())
    f = _SQM_LOOKUP(unit)
    return a["value"] * f if f else None


def _SQM_LOOKUP(unit):
    if unit in _SQM:
        return _SQM[unit]
    for k, v in _SQM.items():
        if unit.startswith(k):
            return v
    return None


def areas_consistent(a_list: list, b_list: list, tol=0.05):
    """Return (consistent|inconsistent|unknown, detail)."""
    A = [x for x in (area_sqm(a) for a in a_list) if x]
    B = [x for x in (area_sqm(b) for b in b_list) if x]
    if not A or not B:
        return "unknown", "Area not found in both documents."
    for x in A:
        for y in B:
            if abs(x - y) / max(x, y) <= tol:
                return "consistent", f"{x:,.1f} sq.m vs {y:,.1f} sq.m"
    return "inconsistent", f"Areas differ: {A[0]:,.1f} sq.m vs {B[0]:,.1f} sq.m"
