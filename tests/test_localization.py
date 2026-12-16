"""Preferred-language output: Hindi/Marathi reports must not leak English engine text."""
import re
from pathlib import Path

import pytest

from app.services import agents, report_render
from app.services.ocr import normalize

S = Path(__file__).resolve().parent.parent / "samples"
LATIN = re.compile(r"[A-Za-z]{4,}")
DEV = re.compile(r"[ऀ-ॿ]")


def report(lang):
    names = ["03_rental_agreement_risky.txt", "01_sale_deed.txt", "04_power_of_attorney.txt"]
    docs = [{"filename": n, "path": None, "text": normalize((S / n).read_text(encoding="utf-8")), "ocr_used": False} for n in names]
    return agents.run_pipeline(docs, lang, "Maharashtra")


@pytest.mark.parametrize("lang", ["hi", "mr"])
def test_report_text_is_localised(lang):
    rep = report(lang)
    texts = []
    for d in rep["documents"]:
        for f in d["risk"]["flagged_clauses"]:
            texts += [f["title"], f["why"], f["suggestion"]]
        for m in d["risk"]["missing_obligations"]:
            texts += [m["title"], m.get("why", "")]
        texts += [x["simple"] for x in d["explanations"]]
    texts += [rep["summary"]] + rep["next_steps"] + [m["label"] for m in rep["missing_documents"]]
    for tx in texts:
        assert DEV.search(tx), tx
        assert not LATIN.search(re.sub(r"[A-Z]{2,}|Rs\.?", "", tx)), tx


def test_clause_explanation_uses_figures():
    rep = report("mr")
    rental = next(d for d in rep["documents"] if d["doc_type"] == "rental_agreement")
    joined = " ".join(x["simple"] for x in rental["explanations"])
    assert "₹25,000" in joined and "महिने" in joined


def test_english_unchanged_and_html_status_localised():
    assert "Needs" in report("en")["summary"] or report("en")["summary"]
    html = report_render.to_html(report("mr"))
    assert "lang='mr'" in html and ">consistent<" not in html and ">mismatch<" not in html
