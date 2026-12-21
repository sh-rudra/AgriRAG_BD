from __future__ import annotations

from functools import lru_cache
from typing import Iterable

import numpy as np

E5_MODEL = "intfloat/multilingual-e5-small"
QWEN_MODEL = "Qwen/Qwen3-Embedding-0.6B"
SUPPORTED_MODELS = {E5_MODEL, QWEN_MODEL}


class AgriculturalEmbeddings:
    def __init__(self, model_name: str):
        if model_name not in SUPPORTED_MODELS:
            raise ValueError(f"Unsupported embedding model: {model_name}")
        from huggingface_hub import snapshot_download
        from huggingface_hub.errors import LocalEntryNotFoundError
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        try:
            # Avoid remote metadata checks when a deployment cache is already warm.
            model_path = snapshot_download(repo_id=model_name, local_files_only=True)
        except LocalEntryNotFoundError:
            model_path = model_name
        self.model = SentenceTransformer(model_path)
        if model_name == QWEN_MODEL:
            # Corpus chunks are intentionally short; avoid carrying the 32k model
            # limit through CPU inference bookkeeping.
            self.model.max_seq_length = 1024

    def _documents(self, texts: Iterable[str]) -> list[str]:
        values = list(texts)
        return [f"passage: {x}" for x in values] if self.model_name == E5_MODEL else values

    def _queries(self, texts: Iterable[str]) -> list[str]:
        values = list(texts)
        if self.model_name == E5_MODEL:
            return [f"query: {x}" for x in values]
        instruction = (
            "Instruct: Given an agricultural question in Bangla or English, "
            "retrieve relevant passages that answer it\nQuery: "
        )
        return [instruction + x for x in values]

    def embed_documents(self, texts: Iterable[str]) -> np.ndarray:
        return np.asarray(
            self.model.encode(
                self._documents(texts), normalize_embeddings=True, show_progress_bar=True,
                batch_size=64,
            ),
            dtype="float32",
        )

    def embed_queries(self, texts: Iterable[str]) -> np.ndarray:
        return np.asarray(
            self.model.encode(
                self._queries(texts), normalize_embeddings=True, show_progress_bar=False,
                batch_size=64,
            ),
            dtype="float32",
        )

    def embed_query(self, text: str) -> np.ndarray:
        return self.embed_queries([text])[0]


@lru_cache(maxsize=2)
def get_embeddings(model_name: str) -> AgriculturalEmbeddings:
    return AgriculturalEmbeddings(model_name)

