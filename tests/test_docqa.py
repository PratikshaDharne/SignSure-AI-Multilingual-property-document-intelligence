"""Document-grounded assistant: answers come from the user's own uploaded text."""
from pathlib import Path

import pytest

from app.services import docqa
from app.services.ocr import normalize

S = Path(__file__).resolve().parent.parent / "samples"


def corpus():
    names = ["01_sale_deed.txt", "03_rental_agreement_risky.txt", "08_rental_agreement_bandra.txt", "04_power_of_attorney.txt"]
    return [{"id": i, "filename": n, "text": normalize((S / n).read_text(encoding="utf-8")), "analysis_id": 1} for i, n in enumerate(names)]


def ask(q, lang="en"):
    return docqa.answer(q, corpus(), lang, "Maharashtra")


def test_start_date_with_misspelt_place_picks_right_document():
    r = ask("What was starting date of agreement for the flat of Bandara?")
    assert "08_rental_agreement_bandra.txt" in r["answer"] and "1 June 2025" in r["answer"]
    assert "03_rental" not in r["answer"] and r["doc_sources"][0]["quote"]


def test_amounts_use_indian_grouping_and_are_exact():
    assert "Rs. 3,30,000" in ask("What is the security deposit for the Bandra flat?")["answer"]
    assert "55,000" in ask("monthly rent for flat in Bandra")["answer"]


def test_end_date_is_calculated_and_labelled():
    a = ask("when does the Bandra agreement end")["answer"]
    assert "30 April 2026" in a and "does not state an end date directly" in a


def test_marathi_question_and_answer():
    a = ask("बांद्रा फ्लॅटचे भाडे किती आहे", "mr")["answer"]
    assert "₹55,000" in a and "08_rental" in a


def test_all_documents_searched_when_no_place_named():
    a = ask("What is the notice period?")["answer"]
    assert "03_rental" in a and "08_rental" in a


def test_unknown_place_is_not_guessed():
    a = ask("What was the start date for the flat in Kalyan?")["answer"]
    assert "could not find" in a.lower() and "2025" not in a


def test_missing_fact_is_not_invented():
    r = ask("what is the colour of the car in the agreement")
    assert "will not guess" in r["answer"]


def test_no_documents_falls_back_to_legal_kb():
    r = docqa.answer("Does a rental agreement need to be registered?", [], "en", "Maharashtra")
    assert "not uploaded any documents" in r["answer"] and r["doc_sources"] == []


def test_floor_question_offline_gives_a_sentence():
    t = normalize((S / "standard" / "SaleDeed_English.txt").read_text(encoding="utf-8"))
    r = docqa._rule_answer("Flat no 502 is on which floor?", [{"id": 1, "filename": "d.pdf", "text": t, "analysis_id": 1}], "en", "Maharashtra")
    assert "Flat No. 502 is on the fifth floor of Sai Residency" in r["answer"] and "does not say how many floors" in r["answer"]
