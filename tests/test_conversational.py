"""LLM-first answering: the model gets the question + document passages and replies in its own words; quotes are verified."""
import json

from app.services import docqa, llm
from tests.test_docqa import S, corpus
from app.services.ocr import normalize


def deed_docs():
    t = normalize((S / "standard" / "SaleDeed_English.txt").read_text(encoding="utf-8"))
    return [{"id": 1, "filename": "SaleDeed_English.pdf", "text": t, "analysis_id": 1}]


def fake_llm(monkeypatch, reply, seen):
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "k"); monkeypatch.setattr(llm, "LLM_PROVIDERS", ["gemini"])

    def gen(prompt, max_tokens=900, json_mode=False):
        seen.append(prompt)
        return (json.dumps(reply), "gemini") if "Return ONLY JSON: {\"answer\"" in prompt else (json.dumps({"standalone": "q", "queries": []}), "gemini")
    monkeypatch.setattr(llm, "generate", gen)


def test_llm_reads_document_and_answers_naturally(monkeypatch):
    seen = []
    fake_llm(monkeypatch, {"answer": "Flat No. 502 is on the fifth floor of Sai Residency [1]. The deed does not say how many floors the building has.",
                           "citations": [{"n": 1, "quote": "Flat No. 502, fifth floor"}]}, seen)
    r = docqa.answer("Flat no 502 is on which floor?", deed_docs(), "en", "Maharashtra")
    assert r["engine"] == "gemini" and r["answer"].startswith("Flat No. 502 is on the fifth floor")
    assert "fifth floor" in seen[-1] and "Flat no 502 is on which floor?" in seen[-1] and "does not state" not in r["answer"][:0]
    s = r["doc_sources"][0]
    assert s["filename"] == "SaleDeed_English.pdf" and s["verified"] is True and "fifth floor" in s["quote"]


def test_invented_quote_is_not_shown_as_verified(monkeypatch):
    seen = []
    fake_llm(monkeypatch, {"answer": "It is on floor 9 [1].", "citations": [{"n": 1, "quote": "Flat 502 is on the ninth floor of the tower"}]}, seen)
    r = docqa.answer("which floor?", deed_docs(), "en")
    assert r["doc_sources"][0]["verified"] is False and "ninth" not in r["doc_sources"][0]["quote"]


def test_follow_up_history_reaches_the_model(monkeypatch):
    seen = []
    fake_llm(monkeypatch, {"answer": "Yes [1].", "citations": []}, seen)
    docqa.answer("Is there any document about this place?", deed_docs(), "en", None, 0.2, 5,
                 [{"role": "user", "text": "Village: Hadapsar, Taluka Haveli"}, {"role": "assistant", "text": "ok"}])
    assert any("Hadapsar" in p for p in seen)


def test_provider_failure_falls_back_to_basic_answer(monkeypatch):
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "k"); monkeypatch.setattr(llm, "LLM_PROVIDERS", ["gemini"])
    monkeypatch.setattr(llm, "generate", lambda *a, **k: (None, None))
    r = docqa.answer("What was starting date of agreement for the flat of Bandara?", corpus(), "en", "Maharashtra")
    assert "1 June 2025" in r["answer"] and "did not respond" in r["llm_hint"]
