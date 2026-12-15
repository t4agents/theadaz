"""Generic tool-calling loop. One instance == one agent (prompt + tools)."""

from collections.abc import Sequence
from typing import Any

from insurer_ai.agents.llm import ChatModel
from insurer_ai.agents.models import AgentResult, ToolSpec
from insurer_ai.agents.tool_execution import execute_tool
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
                result = execute_tool(self._tools, call.name, call.arguments, user)
                contexts.extend(result.chunks)
                messages.append({"role": "tool", "tool_call_id": call.id, "content": result.content})

        return AgentResult(UNABLE_MESSAGE, tuple(contexts), tuple(trace))
