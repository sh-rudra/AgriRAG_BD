from __future__ import annotations

import time
from dataclasses import dataclass

import requests

try:
    from .config import Settings
except ImportError:
    from config import Settings


class LLMError(RuntimeError):
    pass


def _openai_output_text(data: dict) -> str:
    """Extract assistant text from a raw Responses API payload."""
    if isinstance(data.get("output_text"), str) and data["output_text"].strip():
        return data["output_text"].strip()
    parts: list[str] = []
    for item in data.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") == "output_text" and content.get("text"):
                parts.append(content["text"])
    if not parts:
        raise LLMError("OpenAI returned no usable answer")
    return "\n".join(parts).strip()


@dataclass
class LLMClient:
    settings: Settings

    def _post(self, url: str, *, headers: dict[str, str], payload: dict) -> dict:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = requests.post(
                    url, headers=headers, json=payload, timeout=self.settings.request_timeout
                )
                if response.status_code in {429, 500, 502, 503, 504}:
                    raise requests.HTTPError(
                        f"temporary provider error ({response.status_code})", response=response
                    )
                if not response.ok:
                    try:
                        error = response.json().get("error", {})
                        detail = error.get("message") or error.get("code")
                    except ValueError:
                        detail = None
                    message = detail or f"provider returned HTTP {response.status_code}"
                    raise LLMError(f"The language-model request was rejected: {message}")
                return response.json()
            except (requests.RequestException, ValueError) as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(2**attempt)
        raise LLMError(f"The language-model service is unavailable: {last_error}")

    def generate(self, prompt: str) -> str:
        if not self.settings.api_key:
            raise LLMError(
                f"No {self.settings.llm_provider.upper()} API key is configured. "
                "Add it to .env or the deployment secrets."
            )
        provider = self.settings.llm_provider
        key = self.settings.api_key
        model = self.settings.llm_model
        if provider == "gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            data = self._post(
                url,
                headers={"Content-Type": "application/json", "x-goog-api-key": key},
                payload={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.1, "maxOutputTokens": 700},
                },
            )
            try:
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
            except (KeyError, IndexError) as exc:
                raise LLMError("Gemini returned no usable answer") from exc

        if provider == "openai":
            data = self._post(
                "https://api.openai.com/v1/responses",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                payload={
                    "model": model,
                    "input": prompt,
                    "reasoning": {"effort": self.settings.openai_reasoning_effort},
                    "max_output_tokens": 700,
                    "store": False,
                },
            )
            return _openai_output_text(data)

        data = self._post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            payload={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
                "max_tokens": 700,
            },
        )
        try:
            return data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError) as exc:
            raise LLMError("Groq returned no usable answer") from exc

