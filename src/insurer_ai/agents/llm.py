"""Chat model port and its Azure OpenAI implementation. SDK types stop here."""

from typing import Any, Protocol

from openai import AzureOpenAI, BadRequestError

from insurer_ai.agents.errors import ContentFilteredError
from insurer_ai.agents.models import LLMMessage, ToolCall


class ChatModel(Protocol):
    def complete(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        json_mode: bool = False,
    ) -> LLMMessage: ...


class AzureChatModel:
    def __init__(self, client: AzureOpenAI, deployment: str, temperature: float | None = None) -> None:
        self._client = client
        self._deployment = deployment
        self._temperature = temperature

    def complete(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        json_mode: bool = False,
    ) -> LLMMessage:
        kwargs: dict[str, Any] = {
            "model": self._deployment,
            "messages": messages,
        }
        # Reasoning models (gpt-5*, o-series) reject any non-default temperature; only send it when set.
        if self._temperature is not None:
            kwargs["temperature"] = self._temperature
        if tools:
            kwargs["tools"] = tools
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = self._client.chat.completions.create(**kwargs)
        except BadRequestError as exc:
            if getattr(exc, "code", None) == "content_filter":
                raise ContentFilteredError(str(exc)) from exc
            raise

        message = response.choices[0].message
        calls = tuple(
            ToolCall(id=c.id, name=c.function.name, arguments=c.function.arguments)
            for c in (message.tool_calls or [])
        )
        return LLMMessage(content=message.content, tool_calls=calls)
