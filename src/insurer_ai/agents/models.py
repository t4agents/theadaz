"""Types shared by the agent layer. No behaviour, no SDK imports."""

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol

from insurer_ai.identity import UserContext
from insurer_ai.retrieval.models import RetrievedChunk


class Route(StrEnum):
    POLICY_QA = "policy_qa"
    CLAIMS_STATUS = "claims_status"
    OUT_OF_SCOPE = "out_of_scope"


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str  # raw JSON string produced by the model


@dataclass(frozen=True)
class LLMMessage:
    content: str | None
    tool_calls: tuple[ToolCall, ...] = ()


@dataclass(frozen=True)
class ToolResult:
    content: str  # JSON string returned to the model
    chunks: tuple[RetrievedChunk, ...] = ()


ToolHandler = Callable[[dict[str, Any], UserContext], ToolResult]


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]
    handler: ToolHandler

    def to_openai_schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


@dataclass(frozen=True)
class AgentResult:
    text: str
    contexts: tuple[RetrievedChunk, ...] = ()
    trace: tuple[str, ...] = ()


@dataclass(frozen=True)
class Citation:
    chunk_id: str
    doc_id: str
    title: str
    source_url: str


@dataclass(frozen=True)
class AgentAnswer:
    text: str
    route: Route | None
    blocked: bool = False
    citations: tuple[Citation, ...] = ()
    contexts: tuple[RetrievedChunk, ...] = ()
    trace: tuple[str, ...] = field(default_factory=tuple)


class Agent(Protocol):
    """Anything the orchestrator can hand a message to: the local loop or a Foundry agent."""

    name: str

    def run(self, user_message: str, user: UserContext) -> AgentResult: ...


class Router(Protocol):
    def classify(self, message: str) -> Route: ...
