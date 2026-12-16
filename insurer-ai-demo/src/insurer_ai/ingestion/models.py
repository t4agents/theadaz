"""Data types flowing through the ingestion pipeline."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from insurer_ai.identity import validate_group

_DOC_ID = re.compile(r"^[A-Za-z0-9_\-]{1,100}$")


@dataclass(frozen=True)
class SourceDocument:
    doc_id: str
    title: str
    content: str
    source_url: str
    allowed_groups: tuple[str, ...]

    def __post_init__(self) -> None:
        if not _DOC_ID.match(self.doc_id):
            raise ValueError(f"Invalid doc_id: {self.doc_id!r}")
        # Secure by default: a document without an explicit audience is not ingested.
        if not self.allowed_groups:
            raise ValueError(f"Document {self.doc_id!r} has no allowed_groups")
        for group in self.allowed_groups:
            validate_group(group)


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    content: str
    source_url: str
    allowed_groups: tuple[str, ...]
    chunk_index: int


@dataclass(frozen=True)
class EmbeddedChunk:
    chunk: Chunk
    vector: Sequence[float]


@dataclass(frozen=True)
class IngestionReport:
    documents: int
    chunks: int
