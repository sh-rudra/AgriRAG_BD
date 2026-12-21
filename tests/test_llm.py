from src.config import Settings
from src.llm import LLMClient, LLMError, _openai_output_text
import pytest


def test_openai_uses_responses_api(monkeypatch):
    settings = Settings(
        llm_provider="openai",
        llm_model="gpt-6.2-sol",
        openai_api_key="test-key",
    )
    client = LLMClient(settings)
    captured = {}

    def fake_post(url, *, headers, payload):
        captured.update(url=url, headers=headers, payload=payload)
        return {
            "output": [
                {"type": "message", "content": [{"type": "output_text", "text": "Answer [1]."}]}
            ]
        }

    monkeypatch.setattr(client, "_post", fake_post)
    assert client.generate("Grounded prompt") == "Answer [1]."
    assert captured["url"] == "https://api.openai.com/v1/responses"
    assert captured["payload"]["input"] == "Grounded prompt"
    assert captured["payload"]["reasoning"] == {"effort": "low"}
    assert captured["payload"]["store"] is False


def test_openai_response_requires_output_text():
    try:
        _openai_output_text({"output": []})
    except LLMError as exc:
        assert "no usable answer" in str(exc)
    else:
        raise AssertionError("Expected LLMError")


def test_provider_error_body_is_exposed_safely(monkeypatch):
    class FakeResponse:
        status_code = 404
        ok = False

        def json(self):
            return {"error": {"code": "model_not_found", "message": "Requested model is unavailable."}}

    monkeypatch.setattr("src.llm.requests.post", lambda *args, **kwargs: FakeResponse())
    client = LLMClient(Settings(llm_provider="openai", openai_api_key="test-key"))
    with pytest.raises(LLMError, match="Requested model is unavailable"):
        client._post("https://api.openai.com/v1/responses", headers={}, payload={})
