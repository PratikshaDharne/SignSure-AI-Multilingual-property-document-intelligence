"""Hindi / Marathi / English specimen documents (clean text copies, no OCR needed)."""
from pathlib import Path

import pytest

from app.services import agents

S = Path(__file__).resolve().parent.parent / "samples" / "standard"


def run(name, lang):
    t = (S / name).read_text(encoding="utf-8")
    from app.services.ocr import normalize
    return agents.run_pipeline([{"filename": name, "path": None, "text": normalize(t), "ocr_used": False}], lang, "Maharashtra")["documents"][0]


@pytest.mark.parametrize("lang_name,lang", [("English", "en"), ("Hindi", "hi"), ("Marathi", "mr")])
def test_sale_deed_all_languages(lang_name, lang):
    d = run(f"SaleDeed_{lang_name}.txt", lang)
    assert d["doc_type"] == "sale_deed"
    roles = {p["role"] for p in d["entities"]["parties"]}
    assert {"Vendor", "Purchaser"} <= roles
    assert d["entities"]["survey_numbers"] == ["45/2"]
    assert d["risk"]["overall"] == "low"


@pytest.mark.parametrize("lang_name,lang", [("English", "en"), ("Hindi", "hi"), ("Marathi", "mr")])
def test_rental_all_languages(lang_name, lang):
    d = run(f"RentalAgreement_{lang_name}.txt", lang)
    assert d["doc_type"] == "rental_agreement"
    assert {"Landlord", "Tenant"} <= {p["role"] for p in d["entities"]["parties"]}
    titles = {f["category"] for f in d["risk"]["flagged_clauses"]}
    assert "lock_in" in titles
    assert "late_fee" in titles or "unusual_penalty" in titles or any("interest" in c or "fee" in c for c in titles)
    assert any(x["category"] == "deposit" for x in d["explanations"])
