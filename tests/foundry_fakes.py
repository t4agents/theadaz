"""Scripted chat client for exercising Agent Framework agents without a model."""

import asyncio
import json
from collections.abc import Callable, Sequence
from typing import Any

from agent_framework import (
    BaseChatClient,
    ChatResponse,
    ChatResponseUpdate,
    Content,
    FunctionInvocationLayer,
    Message,
    ResponseStream,
)

Brain = Callable[[str, Sequence[Message]], ChatResponse]


def text_reply(text: str) -> ChatResponse:
    return ChatResponse(messages=[Message("assistant", [text])])


def call_reply(name: str, **arguments: Any) -> ChatResponse:
    call = Content.from_function_call(call_id=f"call-{name}", name=name, arguments=json.dumps(arguments))
    return ChatResponse(messages=[Message("assistant", [call])])


def has_tool_result(messages: Sequence[Message]) -> bool:
    return any(m.role == "tool" for m in messages)


def tool_output(messages: Sequence[Message]) -> str:
    """Concatenated results of every tool call in the conversation."""
    parts = [str(c.result) for m in messages if m.role == "tool" for c in m.contents if c.result is not None]
    return " ".join(parts)


def role_of(messages: Sequence[Message], options: Any = None) -> str:
    """Which agent is asking: identified by its system prompt."""
    system = (options or {}).get("instructions") or next(
        (m.text for m in messages if m.role == "system"), ""
    )
    if "front desk" in system:
        return "orchestrator"
    if "knowledge assistant" in system:
        return "policy"
    if "claims status assistant" in system:
        return "claims"
    return "unknown"


class ScriptedFoundryClient(FunctionInvocationLayer, BaseChatClient):
    def __init__(self, brain: Brain) -> None:
        super().__init__()
        self._brain = brain
        self.calls: list[tuple[str, list[Message]]] = []

    def _inner_get_response(self, *, messages, stream, options, **kwargs):  # type: ignore[override]
        who = role_of(messages, options)
        self.calls.append((who, list(messages)))
        response = self._brain(who, messages)
        if not stream:
            done = asyncio.get_running_loop().create_future()
            done.set_result(response)
            return done

        async def updates():
            for message in response.messages:
                yield ChatResponseUpdate(contents=list(message.contents), role=message.role)

        return ResponseStream(updates(), finalizer=ChatResponse.from_updates)

