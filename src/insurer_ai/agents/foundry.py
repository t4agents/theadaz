"""Microsoft Foundry Agent Service runners. SDK types stop here, like llm.py for chat completions.

The agents themselves (instructions + function schemas) live in the Foundry project and are
created by scripts/create_agents.py. Function tools are executed client-side, in this process:
Foundry returns a `function_call`, we run the handler with the caller's identity taken from the
request context, and send back a `function_call_output`. The model never sees or supplies identity.
"""

import json
import logging
import re
from typing import Any

from openai import BadRequestError

from insurer_ai.agents.errors import ContentFilteredError
from insurer_ai.agents.models import AgentResult, Route, ToolSpec
from insurer_ai.agents.tool_execution import execute_tool
from insurer_ai.guardrails.messages import UNABLE_MESSAGE
from insurer_ai.identity import UserContext
from insurer_ai.retrieval.models import RetrievedChunk

logger = logging.getLogger("insurer_ai.foundry")

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def _create_response(client: Any, **kwargs: Any) -> Any:
    """responses.create on a client already bound to one Foundry agent."""
    try:
        return client.responses.create(**kwargs)
    except BadRequestError as exc:
        if getattr(exc, "code", None) == "content_filter":
            raise ContentFilteredError(str(exc)) from exc
        raise


def _function_calls(response: Any) -> list[Any]:
    return [i for i in (response.output or []) if getattr(i, "type", None) == "function_call"]


class FoundryToolAgent:
    """One Foundry prompt agent plus the local handlers for its function tools."""

    def __init__(
        self,
        name: str,
        openai_client: Any,
        tools: list[ToolSpec],
        max_steps: int = 5,
    ) -> None:
        self.name = name
        self._client = openai_client
        self._tools = {t.name: t for t in tools}
        self._max_steps = max_steps

    def run(self, user_message: str, user: UserContext) -> AgentResult:
        contexts: list[RetrievedChunk] = []
        trace: list[str] = []
        conversation = self._client.conversations.create()
        try:
            response = _create_response(
                self._client, input=user_message, conversation=conversation.id
            )
            steps = 0
            while True:
                calls = _function_calls(response)
                if not calls:
                    if getattr(response, "status", None) == "failed":
                        return AgentResult(UNABLE_MESSAGE, tuple(contexts), tuple(trace))
                    return AgentResult(response.output_text or "", tuple(contexts), tuple(trace))
                if steps >= self._max_steps:
                    return AgentResult(UNABLE_MESSAGE, tuple(contexts), tuple(trace))
                steps += 1

                outputs = []
                for call in calls:
                    trace.append(f"{self.name}:tool:{call.name}({call.arguments})")
                    result = execute_tool(self._tools, call.name, call.arguments, user)
                    contexts.extend(result.chunks)
                    outputs.append(
                        {
                            "type": "function_call_output",
                            "call_id": call.call_id,
                            "output": result.content,
                        }
                    )
                response = _create_response(self._client, input=outputs, conversation=conversation.id)
        finally:
            self._delete_conversation(conversation.id)

    def _delete_conversation(self, conversation_id: str) -> None:
        try:
            self._client.conversations.delete(conversation_id)
        except Exception:  # noqa: BLE001 - cleanup must never mask the real result or error
            logger.warning("Could not delete Foundry conversation %s", conversation_id)


class FoundryRouterAgent:
    """Router as a Foundry agent with no tools: one stateless call, JSON out, fail closed."""

    def __init__(self, openai_client: Any) -> None:
        self._client = openai_client

    def classify(self, message: str) -> Route:
        response = _create_response(self._client, input=message)
        text = _FENCE.sub("", (response.output_text or "").strip())
        try:
            return Route(json.loads(text)["route"])
        except (json.JSONDecodeError, KeyError, ValueError, TypeError):
            return Route.OUT_OF_SCOPE  # fail closed
