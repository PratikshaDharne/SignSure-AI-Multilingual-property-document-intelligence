"""Gemini -> Groq -> offline fallback chain (HTTP mocked; no real keys needed)."""
import httpx
import pytest

from app.services import docqa, llm
from tests.test_docqa import corpus


class Resp:
    def __init__(self, code, data):
        self.status_code, self._d = code, data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("x", request=None, response=None)

    def json(self):
        return self._d


def setup_keys(monkeypatch, gemini=True, groq=True):
    monkeypatch.setattr(llm, "LLM_PROVIDERS", ["gemini", "groq"])
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "g" if gemini else "")
    monkeypatch.setattr(llm, "GROQ_API_KEY", "q" if groq else "")


def fake(calls, gemini_code=200):
    def post(url, **kw):
        calls.append(url)
        if "googleapis" in url:
            if gemini_code != 200:
                return Resp(gemini_code, {})
            return Resp(200, {"candidates": [{"content": {"parts": [{"text": "GEMINI says 1 June 2025 [1]"}]}}]})
        return Resp(200, {"choices": [{"message": {"content": "GROQ says 1 June 2025 [1]"}}]})
    return post


def test_gemini_used_first(monkeypatch):
    setup_keys(monkeypatch); calls = []
    monkeypatch.setattr(llm.httpx, "post", fake(calls))
    text, prov = llm.generate("hi")
    assert prov == "gemini" and "GEMINI" in text and len(calls) == 1


def test_groq_used_when_gemini_fails(monkeypatch):
    setup_keys(monkeypatch); calls = []
    monkeypatch.setattr(llm.httpx, "post", fake(calls, gemini_code=429))
    text, prov = llm.generate("hi")
    assert prov == "groq" and "GROQ" in text and "googleapis" in calls[0] and "groq" in calls[1]


def test_groq_used_when_no_gemini_key(monkeypatch):
    setup_keys(monkeypatch, gemini=False); calls = []
    monkeypatch.setattr(llm.httpx, "post", fake(calls))
    assert llm.generate("hi")[1] == "groq" and len(calls) == 1


def test_all_fail_returns_none_and_assistant_still_answers(monkeypatch):
    setup_keys(monkeypatch)
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: (_ for _ in ()).throw(httpx.ConnectError("down")))
    assert llm.generate("hi") == (None, None)
    r = docqa.answer("What was starting date of agreement for the flat of Bandara?", corpus(), "en", "Maharashtra")
    assert "1 June 2025" in r["answer"] and r["engine"] == "template"


def test_assistant_reports_provider(monkeypatch):
    setup_keys(monkeypatch); calls = []
    monkeypatch.setattr(llm.httpx, "post", fake(calls, gemini_code=500))
    r = docqa.answer("What was starting date of agreement for the flat of Bandara?", corpus(), "en", "Maharashtra")
    assert r["engine"] == "groq" and "GROQ" in r["answer"]
