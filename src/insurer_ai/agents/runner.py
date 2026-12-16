"""Generic tool-calling loop. One instance == one agent (prompt + tools)."""

import json
from collections.abc import Sequence
from typing import Any

from insurer_ai.agents.llm import ChatModel
from insurer_ai.agents.models import AgentResult, ToolResult, ToolSpec
from insurer_ai.guardrails.messages import UNABLE_MESSAGE
from insurer_ai.identity import UserContext
from insurer_ai.retrieval.models import RetrievedChunk


class ToolCallingAgent:
    def __init__(
        self,
        name: str,
        system_prompt: str,
        model: ChatModel,
        tools: Sequence[ToolSpec],
        max_steps: int = 5,
    ) -> None:
        self.name = name
        self._system_prompt = system_prompt
        self._model = model
        self._tools = {t.name: t for t in tools}
        self._schemas = [t.to_openai_schema() for t in tools]
        self._max_steps = max_steps

    def run(self, user_message: str, user: UserContext) -> AgentResult:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self._system_prompt},
            {"role": "user", "content": user_message},
        ]
        contexts: list[RetrievedChunk] = []
        trace: list[str] = []

        for _ in range(self._max_steps):
            reply = self._model.complete(messages, tools=self._schemas)
            if not reply.tool_calls:
                return AgentResult(reply.content or "", tuple(contexts), tuple(trace))

            messages.append(
                {
                    "role": "assistant",
                    "content": reply.content,
                    "tool_calls": [
                        {
                            "id": c.id,
                            "type": "function",
                            "function": {"name": c.name, "arguments": c.arguments},
                        }
                        for c in reply.tool_calls
                    ],
                }
            )
            for call in reply.tool_calls:
                trace.append(f"{self.name}:tool:{call.name}({call.arguments})")
                result = self._execute(call.name, call.arguments, user)
                contexts.extend(result.chunks)
                messages.append({"role": "tool", "tool_call_id": call.id, "content": result.content})

        return AgentResult(UNABLE_MESSAGE, tuple(contexts), tuple(trace))

    def _execute(self, name: str, raw_arguments: str, user: UserContext) -> ToolResult:
        spec = self._tools.get(name)
        if spec is None:
            return ToolResult(json.dumps({"error": f"unknown tool {name}"}))
        try:
            arguments = json.loads(raw_arguments or "{}")
        except json.JSONDecodeError:
            return ToolResult(json.dumps({"error": "arguments must be valid JSON"}))
        # The caller identity comes from the runtime, never from model-supplied arguments,
        # so a prompt-injected model cannot widen its own access.
        return spec.handler(arguments, user)
