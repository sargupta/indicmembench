"""Lightweight, prompt-cached LLM REST client for IndicMemBench writers, judges, and readers."""

from __future__ import annotations

import os
from typing import Any

import httpx

from generator.dialogue import PromptCache


class LLMClient:
    """Calls Anthropic, Google Gemini, or OpenAI REST APIs with disk prompt caching."""

    def __init__(self, cache_dir: str = ".cache/prompts", timeout: float = 60.0) -> None:
        self.cache = PromptCache(cache_dir=cache_dir)
        self.timeout = timeout

    def generate(
        self,
        model_family: str,
        model_id: str,
        prompt: str,
        system: str = "",
        temperature: float = 0.0,
        max_tokens: int = 512,
    ) -> str:
        cache_key_model = f"{model_family}:{model_id}:{temperature}:{system}"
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
        resp = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model_id,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()
        data: dict[str, Any] = resp.json()
        return data["choices"][0]["message"]["content"].strip()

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
        resp = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
            },
            json=payload,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["content"][0]["text"].strip()

    def _call_gemini(
        self, model_id: str, prompt: str, system: str, temperature: float, max_tokens: int
    ) -> str:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY environment variable is not set.")
        full_prompt = f"{system}\n\n{prompt}".strip() if system else prompt
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={api_key}"
        resp = httpx.post(
            url,
            json={
                "contents": [{"parts": [{"text": full_prompt}]}],
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": max_tokens,
                },
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
