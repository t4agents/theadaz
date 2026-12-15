import json
from typing import Any

from insurer_ai.agents.models import ToolResult, ToolSpec
from insurer_ai.identity import UserContext
from insurer_ai.retrieval.formatting import chunks_to_json
from insurer_ai.retrieval.ports import Retriever


def build_knowledge_base_tool(retriever: Retriever, top_k: int = 5) -> ToolSpec:
    def handler(arguments: dict[str, Any], user: UserContext) -> ToolResult:
        query = str(arguments.get("query", "")).strip()
        if not query:
            return ToolResult(json.dumps({"error": "query is required"}))
        chunks = retriever.search(query, user, top_k=top_k)
        return ToolResult(content=chunks_to_json(chunks), chunks=tuple(chunks))

    return ToolSpec(
        name="search_knowledge_base",
        description=(
            "Search the insurer's approved knowledge base. Returns passages with a chunk_id "
            "that must be used for citations. Only passages the caller may access are returned."
        ),
        parameters={
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Search query"}},
            "required": ["query"],
        },
        handler=handler,
    )
