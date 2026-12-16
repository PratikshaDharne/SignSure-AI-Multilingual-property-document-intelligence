"""Module 6 - Property ownership verification.

Rules:
 * Nothing is marked "verified" without reliable OFFICIAL evidence returned by
   a records provider. Agreement between uploaded documents is reported as
   "consistent", never "verified".
 * QR codes are never fetched automatically (SSRF / phishing safety): only the
   destination domain is classified.
 * The default provider is "none". Configure RECORDS_PROVIDER=http plus
   RECORDS_API_URL / RECORDS_API_KEY to plug in a licensed land-records API.
"""
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx

from ..config import RECORDS_API_KEY, RECORDS_API_URL, RECORDS_PROVIDER
from .matching import areas_consistent, best_name_match, norm_survey

SELLER_ROLES = {"Vendor", "Seller", "Lessor", "Landlord", "Licensor", "Transferor", "Mortgagor", "Donor", "Principal", "Owner", "Executant"}
RECORD_TYPES = {"ownership_record", "property_tax_receipt", "encumbrance_certificate"}
OFFICIAL_SUFFIXES = (".gov.in", ".nic.in", ".gov", ".mahabhumi.gov.in")
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "rebrand.ly", "is.gd", "shorturl.at", "wa.me"}

POWERS = {
    "sell": r"\bsell\b|\bconvey|\btransfer\s+(?:the\s+)?(?:property|title)|sale\s+deed",
    "lease": r"\blease\b|\blet\s+out\b|rent\s+out|leave\s+and\s+licen[cs]e",
    "mortgage": r"\bmortgage\b|\bborrow\b|\bcharge\b",
    "register": r"sub-?registrar|present\s+(?:the\s+)?documents?\s+for\s+registration|\bregister\b",
    "receive_money": r"receive\s+(?:the\s+)?(?:consideration|sale\s+price|money|payment)",
    "manage": r"\bmanage\b|collect\s+rent|pay\s+(?:taxes|dues)",
}
NEEDS = {"sale_deed": ("sell", "register"), "lease_agreement": ("lease",), "rental_agreement": ("lease",)}


class NoRecordsProvider:
    name = "none"

    def lookup(self, ident: dict):
        return {"status": "not_checked", "reason": "No official records provider is configured."}


class HttpRecordsProvider:
    """Generic JSON provider. Expected response:
    {"found": bool, "owner": str, "survey_number": str, "area_sqm": float, "source": "https://...", "retrieved_at": "ISO"}"""
    name = "http"

    def lookup(self, ident: dict):
        try:
            r = httpx.post(RECORDS_API_URL, json=ident, headers={"Authorization": f"Bearer {RECORDS_API_KEY}"}, timeout=30)
            r.raise_for_status()
            d = r.json()
            if not d.get("source") or not d.get("retrieved_at"):
                return {"status": "not_checked", "reason": "Provider response lacked source evidence."}
            return {"status": "found" if d.get("found") else "not_found", "record": d}
        except Exception as e:  # network / auth / parsing
            return {"status": "error", "reason": f"Records lookup failed: {type(e).__name__}"}


def get_provider():
    return HttpRecordsProvider() if RECORDS_PROVIDER == "http" and RECORDS_API_URL else NoRecordsProvider()


def classify_qr(value: str) -> dict:
    v = value.strip()
    if not re.match(r"^https?://", v, re.I):
        return {"value": v[:200], "status": "not_url", "detail": "QR does not contain a web link; verify manually."}
    host = (urlparse(v).hostname or "").lower()
    if host in SHORTENERS:
        return {"value": v, "host": host, "status": "suspicious", "reason": "shortener", "detail": "Link uses a URL shortener, which hides the real destination."}
    if re.match(r"^\d+\.\d+\.\d+\.\d+$", host):
        return {"value": v, "host": host, "status": "suspicious", "reason": "ip", "detail": "Link points to a raw IP address."}
    if v.lower().startswith("http://"):
        tag = " (insecure http)"
    else:
        tag = ""
    if host.endswith(OFFICIAL_SUFFIXES):
        return {"value": v, "host": host, "status": "official_domain", "insecure": bool(tag),
                "detail": f"Domain looks like an official government site{tag}. Open it yourself and confirm the record matches; this tool did not fetch it."}
    return {"value": v, "host": host, "status": "unrecognised_domain", "insecure": bool(tag),
            "detail": f"Domain {host} is not a recognised government domain{tag}. Treat the document with caution."}


def _seller_names(docs):
    out = []
    for d in docs:
        for p in d["entities"].get("parties", []):
            if p["role"] in SELLER_ROLES:
                out.append((d, p["name"], p["role"]))
    return out


def _record_owners(docs):
    out = []
    for d in docs:
        if d["doc_type"] in RECORD_TYPES:
            for o in d["entities"].get("owners", []):
                out.append((d, o))
    return out


_NEG = re.compile(r"\b(?:not|no|never|neither|nor|without|except|prohibit\w*|barred|restrict\w*)\b", re.I)


def _powers(txt: str):
    """Return (granted, barred) power names, handling negations like 'shall not sell'."""
    granted, barred = [], []
    sentences = re.split(r"(?<=[.;])\s+|\n", txt)
    for k, rx in POWERS.items():
        for sent in sentences:
            m = re.search(rx, sent, re.I)
            if not m:
                continue
            if _NEG.search(sent[: m.start()]):
                if k not in barred:
                    barred.append(k)
            elif k not in granted:
                granted.append(k)
    granted = [g for g in granted if g not in barred or g in granted]
    # a power both granted in one sentence and barred in another is treated as barred (conservative)
    granted = [g for g in granted if g not in barred]
    return granted, barred


def check_poa(docs):
    checks = []
    poas = [d for d in docs if d["doc_type"] == "power_of_attorney"]
    others = [d for d in docs if d["doc_type"] in NEEDS]
    for poa in poas:
        txt = poa["text"]
        granted, barred = _powers(txt)
        principal = next((p["name"] for p in poa["entities"]["parties"] if p["role"] in ("Principal", "Owner")), None)
        agent = next((p["name"] for p in poa["entities"]["parties"] if p["role"] in ("Agent", "Attorney")), None)
        pp = {"file": poa["filename"], "granted": granted, "barred": barred, "principal": principal, "agent": agent,
              "match": None, "mismatch": False, "lacking": [], "irrevocable": bool(re.search(r"irrevocabl|अपरिवर्तनीय|अप्रतिसंहरणीय|रद्द\s*न\s*होणारे", txt, re.I))}
        det = [f"Powers granted: {', '.join(granted) or 'none clearly stated'}."]
        if barred:
            det.append(f"Expressly NOT permitted: {', '.join(barred)}.")
        status = "consistent"
        if principal:
            owners = _record_owners(docs)
            if owners:
                m = best_name_match(principal, [o for _, o in owners])
                if m["level"] == "mismatch":
                    status = "mismatch"
                    pp["mismatch"] = True
                    det.append(f"Principal '{principal}' does not match record owner(s).")
                else:
                    pp["match"] = {"cand": m["candidate"], "level": m["level"]}
                    det.append(f"Principal matches record owner '{m['candidate']}' ({m['level']}).")
        else:
            status = "insufficient"
            det.append("Principal could not be identified.")
        for t in others:
            need = NEEDS[t["doc_type"]]
            lacking = [n for n in need if n not in granted]
            if lacking:
                pp["lacking"].append({"doc_type": t["doc_type"], "powers": lacking})
                status = "mismatch"
                det.append(f"POA does not clearly grant power to {', '.join(lacking)}, which the {t['label'].lower()} requires.")
        if re.search(r"irrevocabl", txt, re.I):
            det.append("Describes itself as irrevocable; legal effect must be confirmed by a lawyer.")
        det.append("Confirm the principal is alive, the POA is properly stamped/authenticated, and it has not been revoked. "
                   "A POA alone does not transfer ownership.")
        checks.append({"id": "poa", "title": f"Power-of-attorney authority ({poa['filename']})", "status": status,
                       "code": "poa", "p": pp, "detail": " ".join(det), "evidence": [{"document": poa["filename"], "agent": agent, "principal": principal}]})
    return checks


def verify(docs: list, qr_by_doc: dict = None) -> dict:
    """docs: list of {filename, doc_type, label, text, entities}. Returns checks + overall."""
    checks = []
    provider = get_provider()
    sellers = _seller_names(docs)
    owners = _record_owners(docs)

    # 1. Owner/seller name matching
    if sellers and owners:
        for d, name, role in sellers:
            if d["doc_type"] in RECORD_TYPES:
                continue
            m = best_name_match(name, [o for _, o in owners])
            status = {"match": "consistent", "possible": "review", "mismatch": "mismatch"}[m["level"]]
            checks.append({"id": "owner_name", "code": "owner_name", "p": {"role": role, "name": name, "file": d["filename"], "cand": m["candidate"], "score": m["score"]},
                           "title": f"{role} vs record owner", "status": status,
                           "detail": f"'{name}' ({role}, {d['filename']}) vs '{m['candidate']}' - similarity {m['score']}%. "
                                     "Spelling, initials and transliteration differences can lower scores.",
                           "evidence": [{"document": d["filename"], "value": name}, {"value": m["candidate"]}]})
    else:
        checks.append({"id": "owner_name", "code": "owner_insufficient", "p": {}, "title": "Seller / owner name", "status": "insufficient",
                       "detail": "Need both a transaction document naming the seller and an ownership record naming the owner.",
                       "evidence": []})

    # 2. Survey number and property ID
    for key, label, norm in (("survey_numbers", "Survey number", norm_survey), ("property_ids", "Property ID", lambda x: x.lower())):
        per_doc = [(d, {norm(v) for v in d["entities"].get(key, [])}) for d in docs]
        per_doc = [(d, s) for d, s in per_doc if s]
        if len(per_doc) < 2:
            checks.append({"id": key, "code": "ident_insufficient", "p": {"kind": key}, "title": f"{label} comparison", "status": "insufficient",
                           "detail": f"{label} found in fewer than two documents.", "evidence": []})
            continue
        common = set.intersection(*[s for _, s in per_doc])
        if common:
            checks.append({"id": key, "code": "ident_consistent", "p": {"kind": key, "common": ", ".join(sorted(common))}, "title": f"{label} comparison", "status": "consistent",
                           "detail": f"Common {label.lower()}: {', '.join(sorted(common))}.",
                           "evidence": [{"document": d["filename"], "values": sorted(s)} for d, s in per_doc]})
        else:
            checks.append({"id": key, "code": "ident_mismatch", "p": {"kind": key}, "title": f"{label} comparison", "status": "mismatch",
                           "detail": f"No common {label.lower()} across documents.",
                           "evidence": [{"document": d["filename"], "values": sorted(s)} for d, s in per_doc]})

    # 3. Area / address consistency
    with_area = [d for d in docs if d["entities"].get("areas")]
    if len(with_area) >= 2:
        verdict, detail = areas_consistent(with_area[0]["entities"]["areas"], with_area[1]["entities"]["areas"])
        _m = re.findall(r"([\d,.]+) sq\.m", detail)
        checks.append({"id": "area", "code": "area_" + verdict, "p": {"a": _m[0] if _m else "", "b": _m[1] if len(_m) > 1 else ""}, "title": "Area consistency", "status": {"consistent": "consistent", "inconsistent": "mismatch", "unknown": "insufficient"}[verdict],
                       "detail": detail, "evidence": [{"document": d["filename"], "values": [a["raw"] for a in d["entities"]["areas"]]} for d in with_area[:2]]})
    else:
        checks.append({"id": "area", "code": "area_insufficient", "p": {}, "title": "Area consistency", "status": "insufficient", "detail": "Area found in fewer than two documents.", "evidence": []})

    # 4. POA authority
    checks.extend(check_poa(docs))

    # 5. QR codes
    for fn, vals in (qr_by_doc or {}).items():
        for v in vals:
            q = classify_qr(v)
            st = {"official_domain": "review", "suspicious": "mismatch", "unrecognised_domain": "review", "not_url": "insufficient"}[q["status"]]
            checks.append({"id": "qr", "code": "qr", "p": {"file": fn, "status": q["status"], "reason": q.get("reason"), "host": q.get("host", ""), "insecure": q.get("insecure", False)}, "title": f"QR code on {fn}", "status": st, "detail": q["detail"], "evidence": [q]})

    # 6. Official records lookup
    ident = {"owners": [o for _, o in owners][:3], "survey_numbers": sorted({s for d in docs for s in d["entities"].get("survey_numbers", [])})[:3],
             "property_ids": sorted({s for d in docs for s in d["entities"].get("property_ids", [])})[:3]}
    res = provider.lookup(ident) if (ident["survey_numbers"] or ident["property_ids"]) else {"status": "not_checked", "reason": "No survey number or property ID to look up."}
    verified = False
    if res["status"] == "found":
        rec = res["record"]
        m = best_name_match(rec.get("owner", ""), ident["owners"] or [s[1] for s in sellers]) if rec.get("owner") else {"level": "unknown"}
        if m["level"] == "match":
            verified = True
            checks.append({"id": "official", "code": "official_verified", "p": {"src": rec["source"], "at": rec["retrieved_at"]}, "title": "Official record check", "status": "verified",
                           "detail": f"Official record found and owner matches. Source: {rec['source']} (retrieved {rec['retrieved_at']}).",
                           "evidence": [rec]})
        else:
            checks.append({"id": "official", "code": "official_owner_mismatch", "p": {}, "title": "Official record check", "status": "mismatch",
                           "detail": "Official record found but the owner name does not match the documents.", "evidence": [rec]})
    elif res["status"] == "not_found":
        checks.append({"id": "official", "code": "official_not_found", "p": {}, "title": "Official record check", "status": "mismatch",
                       "detail": "No matching official record was found for the identifiers supplied.", "evidence": []})
    else:
        checks.append({"id": "official", "code": "official_nc", "p": {"reason": res.get("reason", "")}, "title": "Official record check", "status": "not_checked",
                       "detail": res.get("reason", "Not checked.") + " Verify manually on the state land-records portal / Sub-Registrar office.",
                       "evidence": []})

    statuses = [c["status"] for c in checks]
    if verified and "mismatch" not in statuses:
        overall = "verified"
    elif "mismatch" in statuses:
        overall = "discrepancies_found"
    elif "consistent" in statuses:
        overall = "consistent_unverified"
    else:
        overall = "insufficient_evidence"
    return {"overall": overall, "checks": checks, "provider": provider.name,
            "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "note": "'Verified' is used only when an official record source confirms the match. 'Consistent' means uploaded documents agree with each other."}
