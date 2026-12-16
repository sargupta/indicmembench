# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Lightweight, prompt-cached LLM REST client for IndicMemBench writers, judges, and readers."""

from __future__ import annotations

import os
import time
from typing import Any

import httpx

from generator.dialogue import PromptCache

_RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class LLMClient:
    """Calls Anthropic, Google Gemini, or OpenAI REST APIs with disk prompt caching."""

    def __init__(self, cache_dir: str = ".cache/prompts", timeout: float = 60.0, max_retries: int = 4) -> None:
        self.cache = PromptCache(cache_dir=cache_dir)
        self.timeout = timeout
        self.max_retries = max_retries

    def _post_with_retry(self, url: str, **kwargs: Any) -> httpx.Response:
        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = httpx.post(url, timeout=self.timeout, **kwargs)
                if resp.status_code in _RETRYABLE_STATUS and attempt < self.max_retries:
                    retry_after = resp.headers.get("Retry-After")
                    wait = float(retry_after) if (retry_after and retry_after.isdigit()) else (2.0 * (2**attempt))
                    time.sleep(min(wait, 30.0))
                    continue
                resp.raise_for_status()
                return resp
            except httpx.HTTPError as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(2.0 * (2**attempt))
                    continue
                raise
        raise RuntimeError(f"HTTP request failed: {last_exc}")

    def generate(
        self,
        model_family: str,
        model_id: str,
        prompt: str,
        system: str = "",
        temperature: float = 0.0,
        max_tokens: int = 512,
    ) -> str:
        cache_key_model = f"{model_family}:{model_id}:{temperature}:{max_tokens}:{system}"
        cached = self.cache.get(cache_key_model, prompt)
        if cached is not None:
            return cached

        if model_family == "openai":
            text = self._call_openai(model_id, prompt, system, temperature, max_tokens)
        elif model_family == "anthropic":
            text = self._call_anthropic(model_id, prompt, system, temperature, max_tokens)
        elif model_family == "google":
            text = self._call_gemini(model_id, prompt, system, temperature, max_tokens)
        else:
            raise ValueError(f"Unsupported model_family: {model_family}")

        self.cache.put(cache_key_model, prompt, text)
        return text

    def _call_openai(
        self, model_id: str, prompt: str, system: str, temperature: float, max_tokens: int
    ) -> str:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY environment variable is not set.")
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        resp = self._post_with_retry(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model_id,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
        )
        data: dict[str, Any] = resp.json()
        choices = data.get("choices") or []
        if not choices or choices[0].get("message", {}).get("content") is None:
            raise RuntimeError(f"OpenAI returned empty content: {data}")
        return choices[0]["message"]["content"].strip()

    def _call_anthropic(
        self, model_id: str, prompt: str, system: str, temperature: float, max_tokens: int
    ) -> str:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY environment variable is not set.")
        payload: dict[str, Any] = {
            "model": model_id,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            payload["system"] = system
        resp = self._post_with_retry(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
            },
            json=payload,
        )
        data = resp.json()
        blocks = data.get("content") or []
        if not blocks or "text" not in blocks[0]:
            raise RuntimeError(f"Anthropic returned empty content: {data}")
        return blocks[0]["text"].strip()

    def _call_gemini(
        self, model_id: str, prompt: str, system: str, temperature: float, max_tokens: int
    ) -> str:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY environment variable is not set.")
        full_prompt = f"{system}\n\n{prompt}".strip() if system else prompt
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={api_key}"
        resp = self._post_with_retry(
            url,
            json={
                "contents": [{"parts": [{"text": full_prompt}]}],
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": max_tokens,
                },
            },
        )
        data = resp.json()
        candidates = data.get("candidates") or []
        parts = (candidates[0].get("content", {}).get("parts") or []) if candidates else []
        if not parts or "text" not in parts[0]:
            raise RuntimeError(f"Gemini returned no text parts: {data}")
        return parts[0]["text"].strip()
