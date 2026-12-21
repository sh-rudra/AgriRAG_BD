from types import SimpleNamespace

from src.config import Settings
from src.rag_chain import RAGChain, confidence_label, valid_citation_ids


class FakeRetriever:
    def __init__(self, score):
        self.score = score

    def search(self, query, top_k, crop):
        return [{"score": self.score, "text": "rice context", "source_title": "Guide", "source_url": "https://example.org", "page": 1, "chunk_id": "guide:1:0"}]


class FailLLM:
    def generate(self, prompt):
        raise AssertionError("LLM must not run on an abstention")


class CitingLLM:
    def generate(self, prompt):
        return "Use the guidance in the document [1]."


def test_abstain_path_skips_llm():
    settings = Settings(abstain_threshold=0.7)
    chain = RAGChain(settings, retriever=FakeRetriever(0.4), llm=FailLLM())
    result = chain.ask("unrelated question")
    assert result.abstained
    assert result.citations == []


def test_citation_mapping():
    settings = Settings(abstain_threshold=0.5)
    chain = RAGChain(settings, retriever=FakeRetriever(0.9), llm=CitingLLM())
    result = chain.ask("rice question")
    assert not result.abstained
    assert result.citations[0]["id"] == 1
    assert valid_citation_ids("Facts [1], invalid [8].", 2) == {1}


class MixedCitationLLM:
    def generate(self, prompt):
        return "Supported [1], but this reference is invalid [9]."


def test_answer_with_any_invalid_citation_is_rejected():
    settings = Settings(abstain_threshold=0.5)
    chain = RAGChain(settings, retriever=FakeRetriever(0.9), llm=MixedCitationLLM())
    result = chain.ask("rice question")
    assert result.error and "invalid source citation" in result.error
    assert result.citations == []


def test_confidence_comes_from_scores():
    assert confidence_label([0.9, 0.7], 0.67) == "High"
    assert confidence_label([0.4], 0.67) == "Low"


def test_high_similarity_out_of_scope_query_still_abstains():
    chain = RAGChain(Settings(abstain_threshold=0.5), retriever=FakeRetriever(0.95), llm=FailLLM())
    result = chain.ask("Who won the football World Cup?")
    assert result.abstained

