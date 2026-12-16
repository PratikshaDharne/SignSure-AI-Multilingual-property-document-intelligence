"""LLM provider chain: tries each configured provider in order (default Gemini, then Groq)
and returns the first successful answer. Returns None if no provider is configured or all fail,
so callers fall back to the offline rule/template engine. Nothing here is required to run the app.
"""
import logging

import httpx

from ..config import (ANTHROPIC_API_KEY, GEMINI_API_KEY, GEMINI_MODEL, GROQ_API_KEY, GROQ_MODEL, LLM_MODEL,
                      LLM_PROVIDERS, LLM_TIMEOUT)

log = logging.getLogger("signsure.llm")


def _gemini(prompt, max_tokens, json_mode):
    cfg = {"maxOutputTokens": max_tokens, "temperature": 0.2}
    if json_mode:
        cfg["responseMimeType"] = "application/json"
    r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
                   headers={"x-goog-api-key": GEMINI_API_KEY, "content-type": "application/json"},
                   json={"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": cfg}, timeout=LLM_TIMEOUT)
    r.raise_for_status()
    return "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"]).strip()


def _groq(prompt, max_tokens, json_mode):
    body = {"model": GROQ_MODEL, "max_tokens": max_tokens, "temperature": 0.2, "messages": [{"role": "user", "content": prompt}]}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    r = httpx.post("https://api.groq.com/openai/v1/chat/completions",
                   headers={"Authorization": f"Bearer {GROQ_API_KEY}", "content-type": "application/json"}, json=body, timeout=LLM_TIMEOUT)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()


def _anthropic(prompt, max_tokens, json_mode):
    r = httpx.post("https://api.anthropic.com/v1/messages",
                   headers={"x-api-key": ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                   json={"model": LLM_MODEL, "max_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}]}, timeout=LLM_TIMEOUT)
    r.raise_for_status()
    return r.json()["content"][0]["text"].strip()


PROVIDERS = {"gemini": (lambda: GEMINI_API_KEY, _gemini), "groq": (lambda: GROQ_API_KEY, _groq),
             "anthropic": (lambda: ANTHROPIC_API_KEY, _anthropic)}


def available():
    return [n for n in LLM_PROVIDERS if n in PROVIDERS and PROVIDERS[n][0]()]


def generate(prompt: str, max_tokens: int = 900, json_mode: bool = False):
    """Returns (text, provider_name) or (None, None)."""
    for name in available():
        try:
            text = PROVIDERS[name][1](prompt, max_tokens, json_mode)
            if text:
                return text, name
        except Exception as ex:  # quota, network, bad key, safety block ... -> next provider
            log.warning("LLM provider %s failed (%s); trying next", name, type(ex).__name__)
    return None, None
