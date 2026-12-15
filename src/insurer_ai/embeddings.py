"""Embedding port and its Azure OpenAI implementation (used by ingestion and retrieval)."""

from collections.abc import Sequence
from typing import Protocol

from openai import AzureOpenAI


class Embedder(Protocol):
    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


class AzureOpenAIEmbedder:
    def __init__(
        self,
        client: AzureOpenAI,
        deployment: str,
        dimensions: int | None = None,
        batch_size: int = 16,
    ) -> None:
        self._client = client
        self._deployment = deployment
        self._dimensions = dimensions
        self._batch_size = batch_size

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            batch = list(texts[start : start + self._batch_size])
            kwargs: dict = {"model": self._deployment, "input": batch}
            if self._dimensions:
                kwargs["dimensions"] = self._dimensions
            response = self._client.embeddings.create(**kwargs)
            vectors.extend(item.embedding for item in response.data)
        return vectors
