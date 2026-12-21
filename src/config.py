from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


class Settings(BaseSettings):
    """Validated runtime settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    llm_provider: Literal["gemini", "groq", "openai"] | None = None
    llm_model: str | None = None
    gemini_api_key: str | None = None
    groq_api_key: str | None = None
    openai_api_key: str | None = None
    openai_reasoning_effort: Literal["low", "medium", "high", "xhigh", "max"] = "low"
    embedding_model: str = "intfloat/multilingual-e5-small"
    chunk_size: int = Field(700, ge=300, le=2000)
    chunk_overlap: int = Field(100, ge=0, le=500)
    top_k: int = Field(5, ge=1, le=10)
    abstain_threshold: float | None = Field(None, ge=0.0, le=1.0)
    session_query_limit: int = Field(20, ge=1)
    daily_query_limit: int = Field(200, ge=1)
    max_query_chars: int = Field(600, ge=20, le=5000)
    request_timeout: int = Field(45, ge=5, le=180)

    @model_validator(mode="after")
    def choose_provider_and_model(self) -> "Settings":
        if self.llm_provider is None:
            if self.gemini_api_key:
                self.llm_provider = "gemini"
            elif self.groq_api_key:
                self.llm_provider = "groq"
            elif self.openai_api_key:
                self.llm_provider = "openai"
            else:
                self.llm_provider = "openai"
        if not self.llm_model:
            self.llm_model = {
                "gemini": "gemini-2.0-flash",
                "groq": "llama-3.1-8b-instant",
                "openai": "gpt-6.2-sol",
            }[self.llm_provider]
        if self.abstain_threshold is None:
            self.abstain_threshold = (
                0.36 if self.embedding_model == "Qwen/Qwen3-Embedding-0.6B" else 0.83
            )
        return self

    @property
    def api_key(self) -> str | None:
        return {
            "gemini": self.gemini_api_key,
            "groq": self.groq_api_key,
            "openai": self.openai_api_key,
        }[self.llm_provider]

    @property
    def index_slug(self) -> str:
        if self.embedding_model == "intfloat/multilingual-e5-small":
            return "e5-small"
        if self.embedding_model == "Qwen/Qwen3-Embedding-0.6B":
            return "qwen3-0.6b"
        return self.embedding_model.rsplit("/", 1)[-1].lower().replace("_", "-")

    @property
    def index_dir(self) -> Path:
        return ROOT / "index" / self.index_slug


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

