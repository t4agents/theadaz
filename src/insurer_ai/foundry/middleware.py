"""Agent middleware that enforces identity, input and output guardrails around every request."""

from collections.abc import AsyncIterator, Awaitable, Callable

from agent_framework import (
    AgentContext,
    AgentMiddleware,
    AgentResponse,
    AgentResponseUpdate,
    Content,
    Message,
    MiddlewareTermination,
    ResponseStream,
)

from insurer_ai.foundry.entitlements import EntitlementVerifier, extract_token
from insurer_ai.foundry.envelope import AnswerMeta, attach_meta
from insurer_ai.foundry.errors import EntitlementError
from insurer_ai.foundry.request_scope import (
    ROUTE_CLAIMS,
    ROUTE_POLICY,
    RequestScope,
    bind_scope,
)
from insurer_ai.guardrails.input_guard import InputGuard
from insurer_ai.guardrails.messages import (
    BLOCKED_MESSAGE,
    OUT_OF_SCOPE_MESSAGE,
    UNABLE_MESSAGE,
)
from insurer_ai.guardrails.output_guard import OutputGuard

OUT_OF_SCOPE = "out_of_scope"


def _pop_entitlement(messages: list[Message]) -> str | None:
    """Remove every entitlement message so the model never sees it; return the first token."""
    token: str | None = None
    for message in list(messages):
        found = extract_token(message.text or "")
        if found is not None:
            token = token or found
            messages.remove(message)
    return token


def _last_user_index(messages: list[Message]) -> int | None:
    for index in range(len(messages) - 1, -1, -1):
        if messages[index].role == "user":
            return index
    return None


class UserScopeMiddleware(AgentMiddleware):
    def __init__(
        self,
        verifier: EntitlementVerifier,
        input_guard: InputGuard,
        output_guard: OutputGuard,
    ) -> None:
        self._verifier = verifier
        self._input_guard = input_guard
        self._output_guard = output_guard

    async def process(
        self, context: AgentContext, call_next: Callable[[], Awaitable[None]]
    ) -> None:
        token = _pop_entitlement(context.messages)
        if token is None:
            self._terminate(context, UNABLE_MESSAGE, AnswerMeta(trace=("entitlement:missing",)))
        try:
            user = self._verifier.verify(token)  # type: ignore[arg-type]
        except EntitlementError:
            self._terminate(context, UNABLE_MESSAGE, AnswerMeta(trace=("entitlement:invalid",)))

        index = _last_user_index(context.messages)
        if index is None:
            self._terminate(context, UNABLE_MESSAGE, AnswerMeta(trace=("input:no_user_message",)))
        guarded = self._input_guard.check(context.messages[index].text or "")  # type: ignore[index]
        trace = [f"input_guard:{r}" for r in guarded.reasons]
        if not guarded.allowed:
            self._terminate(context, BLOCKED_MESSAGE, AnswerMeta(blocked=True, trace=tuple(trace)))
        context.messages[index] = Message("user", [guarded.text])  # type: ignore[index]

        with bind_scope(user) as scope:
            await call_next()
            # The hosting layer always runs the agent as a stream. Validation needs the complete
            # answer, so the stream is drained here and re-emitted as one validated update.
            produced = await self._drain(context.result)
            final_text, meta = self._finalize(produced, scope, trace)
        context.result = self._package(context, final_text, meta)

    @staticmethod
    async def _drain(result: object) -> AgentResponse:
        if isinstance(result, ResponseStream):
            async for _ in result:
                pass
            return await result.get_final_response()
        return result  # type: ignore[return-value]

    @staticmethod
    def _package(context: AgentContext, text: str, meta: AnswerMeta) -> object:
        body = attach_meta(text, meta)
        if not context.stream:
            return AgentResponse(messages=[Message("assistant", [body])])

        async def single() -> AsyncIterator[AgentResponseUpdate]:
            yield AgentResponseUpdate(contents=[Content.from_text(body)], role="assistant")

        return ResponseStream(
            single(), finalizer=lambda updates: AgentResponse.from_updates(updates)
        )

    def _finalize(
        self, result: AgentResponse, scope: RequestScope, trace: list[str]
    ) -> tuple[str, AnswerMeta]:
        text = result.text or ""
        trace = [*trace, *scope.trace]
        if not scope.routes:
            # The orchestrator answered without delegating: nothing grounded it, so refuse.
            return OUT_OF_SCOPE_MESSAGE, AnswerMeta(route=OUT_OF_SCOPE, trace=(*trace, "route:out_of_scope"))

        route = ROUTE_POLICY if ROUTE_POLICY in scope.routes else ROUTE_CLAIMS
        citations: tuple[dict[str, str], ...] = ()
        if ROUTE_POLICY in scope.routes:
            grounding = self._output_guard.check(text, list(scope.chunks.values()))
            trace.extend(f"output_guard:{r}" for r in grounding.reasons)
            text = grounding.text
            citations = tuple(
                {
                    "chunk_id": c.chunk_id,
                    "doc_id": c.doc_id,
                    "title": c.title,
                    "source_url": c.source_url,
                }
                for c in grounding.cited_chunks
            )
        contexts = tuple(
            {
                "chunk_id": c.chunk_id,
                "doc_id": c.doc_id,
                "title": c.title,
                "content": c.content,
                "source_url": c.source_url,
                "score": c.score,
            }
            for c in scope.chunks.values()
        )
        return text, AnswerMeta(
            route=route, citations=citations, contexts=contexts, trace=tuple(trace)
        )

    def _terminate(self, context: AgentContext, text: str, meta: AnswerMeta) -> None:
        result = self._package(context, text, meta)
        context.result = result
        raise MiddlewareTermination(result=result)
