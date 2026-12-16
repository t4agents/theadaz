"""Test doubles that stand in for Azure services."""

from collections.abc import Sequence

from insurer_ai.agents.models import LLMMessage, ToolCall
from insurer_ai.identity import UserContext
from insurer_ai.ingestion.models import EmbeddedChunk
from insurer_ai.retrieval.models import RetrievedChunk


class ScriptedChatModel:
    """Returns pre-scripted replies in order and records what it was asked."""

    def __init__(self, replies: Sequence[LLMMessage]) -> None:
        self._replies = list(replies)
        self.calls: list[dict] = []

    def complete(self, messages, *, tools=None, json_mode=False) -> LLMMessage:
        self.calls.append({"messages": list(messages), "tools": tools, "json_mode": json_mode})
        return self._replies.pop(0)


class FakeRetriever:
    def __init__(self, chunks: Sequence[RetrievedChunk]) -> None:
        self._chunks = list(chunks)
        self.last_user: UserContext | None = None
        self.last_query: str | None = None

    def search(self, query: str, user: UserContext, top_k: int | None = None) -> list[RetrievedChunk]:
        self.last_user = user
        self.last_query = query
        return self._chunks[: top_k or len(self._chunks)]


class FakeEmbedder:
    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [[float(len(t)), 0.0] for t in texts]


class RecordingIndexer:
    def __init__(self) -> None:
        self.ensured = False
        self.replaced: dict[str, list[EmbeddedChunk]] = {}

    def ensure_index(self) -> None:
        self.ensured = True

    def replace_document_chunks(self, doc_id: str, items: Sequence[EmbeddedChunk]) -> None:
        self.replaced[doc_id] = list(items)


def tool_call_reply(name: str, arguments: str, call_id: str = "call_1") -> LLMMessage:
    return LLMMessage(content=None, tool_calls=(ToolCall(id=call_id, name=name, arguments=arguments),))


def text_reply(text: str) -> LLMMessage:
    return LLMMessage(content=text)


def make_chunk(chunk_id: str = "auto-policy-faq-0", doc_id: str = "auto-policy-faq") -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk_id,
        doc_id=doc_id,
        title="Auto Policy FAQ",
        content="Deductible options are $500, $1,000 or $2,000.",
        source_url="https://example.test/auto",
        score=1.0,
    )
