from src.config import Settings


def test_provider_selection_and_index_slug(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    settings = Settings(groq_api_key="secret", llm_provider=None, llm_model=None)
    assert settings.llm_provider == "groq"
    assert settings.index_slug == "e5-small"


def test_qwen_slug():
    settings = Settings(embedding_model="Qwen/Qwen3-Embedding-0.6B")
    assert settings.index_slug == "qwen3-0.6b"
    assert settings.abstain_threshold == 0.36

