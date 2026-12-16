from pathlib import Path

from app.services import agents, charges, report_render
from app.services.ocr import normalize

S = Path(__file__).resolve().parent.parent / "samples"


def rows(name, lang="en"):
    t = normalize((S / name).read_text(encoding="utf-8"))
    return charges.extract({"filename": name, "text": t}, lang)


def test_rent_deposit_and_late_fee_with_condition():
    r = {x["type"]: x for x in rows("08_rental_agreement_bandra.txt")}
    assert r["rent"]["amount"] == "Rs. 55,000" and r["rent"]["frequency"] == "per month"
    assert r["deposit"]["amount"] == "Rs. 3,30,000" and "Refundable within 30 days" in r["deposit"]["condition"]
    assert r["penalty"]["amount"] == "2%" and r["penalty"]["frequency"] == "per month" and "delayed" in r["penalty"]["condition"]


def test_penalty_after_days_and_forfeiture():
    pen = [x for x in rows("standard/RentalAgreement_English.txt") if x["type"] == "penalty"][0]
    assert "beyond 7 days" in pen["condition"]
    dep = [x for x in rows("03_rental_agreement_risky.txt") if x["type"] == "deposit"][0]
    assert "Forfeited" in dep["condition"] and "24 months" in dep["condition"]


def test_marathi_and_hindi_tables_are_localised():
    mr = rows("standard/RentalAgreement_Marathi.txt", "mr")
    assert any(x["amount"] == "₹75,000" and x["type"] == "deposit" for x in mr)
    assert any("दरमहा" in x["frequency"] and "उशीर" in x["condition"] for x in mr if x["type"] == "penalty")
    hi = rows("standard/RentalAgreement_Hindi.txt", "hi")
    assert any(x["type"] == "rent" and x["amount"] == "₹25,000" for x in hi) and not any(x["amount"] == "₹1,000" and x["type"] == "rent" for x in hi)


def test_report_contains_charges_table_and_renders():
    t = normalize((S / "08_rental_agreement_bandra.txt").read_text(encoding="utf-8"))
    rep = agents.run_pipeline([{"filename": "b.txt", "path": None, "text": t, "ocr_used": False}], "en", "Maharashtra")
    assert rep["charges"] and "Rs. 3,30,000" in report_render.to_html(rep)
    assert report_render.to_pdf(rep)[:4] == b"%PDF"
