"""Heading-aware markdown chunker.

Each chunk is prefixed with "<title> > <heading>" so it keeps its context when embedded.
Sections are packed by paragraph; a single oversized paragraph is split with overlap.
"""

import re
from collections.abc import Iterator

from insurer_ai.ingestion.models import Chunk, SourceDocument

_HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*$")


class MarkdownChunker:
    def __init__(self, max_chars: int = 1200, overlap_chars: int = 150) -> None:
        if overlap_chars >= max_chars:
            raise ValueError("overlap_chars must be smaller than max_chars")
        self._max = max_chars
        self._overlap = overlap_chars

    def chunk(self, doc: SourceDocument) -> list[Chunk]:
        texts: list[str] = []
        for heading, body in self._sections(doc.content):
            prefix = " > ".join(p for p in (doc.title, heading if heading != doc.title else None) if p)
            for piece in self._pack(prefix, body):
                texts.append(f"{prefix}\n\n{piece}")
        return [
            Chunk(
                chunk_id=f"{doc.doc_id}-{index}",
                doc_id=doc.doc_id,
                title=doc.title,
                content=text,
                source_url=doc.source_url,
                allowed_groups=doc.allowed_groups,
                chunk_index=index,
            )
            for index, text in enumerate(texts)
        ]

    @staticmethod
    def _sections(text: str) -> Iterator[tuple[str | None, str]]:
        heading: str | None = None
        lines: list[str] = []
        for line in text.splitlines():
            match = _HEADING.match(line)
            if match:
                body = "\n".join(lines).strip()
                if body:
                    yield heading, body
                heading, lines = match.group(1), []
            else:
                lines.append(line)
        body = "\n".join(lines).strip()
        if body:
            yield heading, body

    def _pack(self, prefix: str, body: str) -> list[str]:
        budget = max(self._max - len(prefix) - 2, self._overlap + 50)
        pieces: list[str] = []
        current = ""
        for paragraph in (p.strip() for p in body.split("\n\n") if p.strip()):
            if len(paragraph) > budget:
                if current:
                    pieces.append(current)
                    current = ""
                pieces.extend(self._hard_split(paragraph, budget))
            elif not current:
                current = paragraph
            elif len(current) + len(paragraph) + 2 <= budget:
                current = f"{current}\n\n{paragraph}"
            else:
                pieces.append(current)
                current = paragraph
        if current:
            pieces.append(current)
        return pieces

    def _hard_split(self, text: str, budget: int) -> list[str]:
        pieces: list[str] = []
        start = 0
        while start < len(text):
            end = min(start + budget, len(text))
            if end < len(text):
                space = text.rfind(" ", start, end)
                if space > start + self._overlap:
                    end = space
            piece = text[start:end].strip()
            if piece:
                pieces.append(piece)
            if end >= len(text):
                break
            start = end - self._overlap  # always > previous start: end > start + overlap
        return pieces
