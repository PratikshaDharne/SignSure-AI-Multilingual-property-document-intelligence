"""Cross-document consistency + missing-document detection (Consistency Agent)."""
import re
from itertools import combinations

from .matching import best_name_match, name_match

REQUIRED_SETS = {
    "sale_deed": [("ownership_record", "Ownership record (7/12, Property Card or Khata)"),
                  ("encumbrance_certificate", "Encumbrance certificate"),
                  ("property_tax_receipt", "Latest property tax receipt")],
    "rental_agreement": [("ownership_record", "Proof of the landlord's ownership"),
                         ("property_tax_receipt", "Latest property tax receipt")],
    "lease_agreement": [("ownership_record", "Proof of the lessor's ownership"),
                        ("encumbrance_certificate", "Encumbrance certificate"),
                        ("property_tax_receipt", "Latest property tax receipt")],
    "power_of_attorney": [("ownership_record", "Ownership record of the principal")],
}


def missing_documents(docs):
    present = {d["doc_type"] for d in docs}
    out = []
    for primary, needs in REQUIRED_SETS.items():
        if primary in present:
            for dt, label in needs:
                if dt not in present and label not in [m["label"] for m in out]:
                    out.append({"doc_type": dt, "label": label, "needed_for": primary})
    return out


def compare(docs):
    findings = []
    for a, b in combinations(docs, 2):
        # party/owner names that should be the same person
        na = [p["name"] for p in a["entities"]["parties"] if p["role"] in ("Vendor", "Seller", "Lessor", "Landlord", "Licensor", "Owner", "Principal")] + a["entities"]["owners"]
        nb = [p["name"] for p in b["entities"]["parties"] if p["role"] in ("Vendor", "Seller", "Lessor", "Landlord", "Licensor", "Owner", "Principal")] + b["entities"]["owners"]
        if na and nb:
            best = max(((name_match(x, y)["score"], x, y) for x in na for y in nb), key=lambda t: t[0])
            level = "match" if best[0] >= 90 else "possible" if best[0] >= 75 else "mismatch"
            findings.append({"documents": [a["filename"], b["filename"]], "field": "Owner / seller name",
                             "status": {"match": "consistent", "possible": "review", "mismatch": "mismatch"}[level],
                             "detail": f"'{best[1]}' vs '{best[2]}' ({best[0]:.0f}% similar)"})
        sa, sb = set(a["entities"]["survey_numbers"]), set(b["entities"]["survey_numbers"])
        if sa and sb:
            ok = bool({re.sub(r"[\s\-]", "/", x) for x in sa} & {re.sub(r"[\s\-]", "/", x) for x in sb})
            findings.append({"documents": [a["filename"], b["filename"]], "field": "Survey number",
                             "status": "consistent" if ok else "mismatch",
                             "detail": f"{', '.join(sorted(sa))} vs {', '.join(sorted(sb))}"})
        ia, ib = set(a["entities"]["property_ids"]), set(b["entities"]["property_ids"])
        if ia and ib:
            ok = bool({x.lower() for x in ia} & {x.lower() for x in ib})
            findings.append({"documents": [a["filename"], b["filename"]], "field": "Property ID",
                             "status": "consistent" if ok else "mismatch",
                             "detail": f"{', '.join(sorted(ia))} vs {', '.join(sorted(ib))}"})
    return findings


def analyse(docs):
    findings = compare(docs)
    mism = sum(1 for f in findings if f["status"] == "mismatch")
    return {"findings": findings, "missing_documents": missing_documents(docs), "mismatch_count": mism,
            "summary": ("No cross-document conflicts found among the fields that could be compared." if findings and not mism
                        else f"{mism} cross-document discrepancy(ies) found." if mism
                        else "Not enough comparable fields across documents (upload at least two related documents).")}
