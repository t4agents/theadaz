"""Shared serialisation of retrieved chunks for LLM tools and the MCP server."""

import json
from collections.abc import Sequence

from insurer_ai.retrieval.models import RetrievedChunk


def chunks_to_payload(chunks: Sequence[RetrievedChunk]) -> list[dict]:
    return [
        {"chunk_id": c.chunk_id, "title": c.title, "source_url": c.source_url, "content": c.content}
        for c in chunks
    ]


def chunks_to_json(chunks: Sequence[RetrievedChunk]) -> str:
    return json.dumps(chunks_to_payload(chunks), ensure_ascii=False)
