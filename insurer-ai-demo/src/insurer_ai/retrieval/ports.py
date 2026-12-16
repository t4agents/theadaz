from typing import Protocol

from insurer_ai.identity import UserContext
from insurer_ai.retrieval.models import RetrievedChunk


class Retriever(Protocol):
    def search(
        self, query: str, user: UserContext, top_k: int | None = None
    ) -> list[RetrievedChunk]: ...
