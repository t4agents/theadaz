"""Interfaces the pipeline depends on. A SharePoint (Microsoft Graph) loader would implement
DocumentLoader without touching the rest of the pipeline."""

from collections.abc import Iterable, Sequence
from typing import Protocol

from insurer_ai.ingestion.models import EmbeddedChunk, SourceDocument


class DocumentLoader(Protocol):
    def load(self) -> Iterable[SourceDocument]: ...


class ChunkIndexer(Protocol):
    def ensure_index(self) -> None: ...

    def replace_document_chunks(self, doc_id: str, items: Sequence[EmbeddedChunk]) -> None: ...
