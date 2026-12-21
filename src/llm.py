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
                response.raise_for_status()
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

        url = {
            "groq": "https://api.groq.com/openai/v1/chat/completions",
            "openai": "https://api.openai.com/v1/chat/completions",
        }[provider]
        data = self._post(
            url,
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
            raise LLMError(f"{provider.title()} returned no usable answer") from exc

