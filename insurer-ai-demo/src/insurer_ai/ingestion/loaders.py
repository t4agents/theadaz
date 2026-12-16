"""Loads markdown files with YAML front matter. Stands in for a SharePoint site-pages loader."""

from collections.abc import Iterator
from pathlib import Path

import yaml

from insurer_ai.ingestion.models import SourceDocument


class MarkdownDirectoryLoader:
    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def load(self) -> Iterator[SourceDocument]:
        for path in sorted(self._directory.glob("*.md")):
            yield self._parse(path)

    @staticmethod
    def _parse(path: Path) -> SourceDocument:
        raw = path.read_text(encoding="utf-8")
        meta: dict = {}
        body = raw
        if raw.startswith("---"):
            _, front_matter, body = raw.split("---", 2)
            meta = yaml.safe_load(front_matter) or {}
        return SourceDocument(
            doc_id=path.stem,
            title=meta.get("title", path.stem),
            content=body.strip(),
            source_url=meta.get("source_url", f"file://{path.name}"),
            allowed_groups=tuple(meta.get("allowed_groups", ())),
        )
