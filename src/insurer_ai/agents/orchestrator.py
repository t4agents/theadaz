"""Multi-agent flow: input guard -> router -> specialist -> output guard."""

from collections.abc import Mapping

from insurer_ai.agents.errors import ContentFilteredError
from insurer_ai.agents.models import AgentAnswer, Citation, Route
from insurer_ai.agents.router import RouterAgent
from insurer_ai.agents.runner import ToolCallingAgent
from insurer_ai.guardrails.input_guard import InputGuard
from insurer_ai.guardrails.messages import (
    BLOCKED_MESSAGE,
    OUT_OF_SCOPE_MESSAGE,
)
from insurer_ai.guardrails.output_guard import OutputGuard
from insurer_ai.identity import UserContext


class Orchestrator:
    def __init__(
        self,
        *,
        router: RouterAgent,
        specialists: Mapping[Route, ToolCallingAgent],
        input_guard: InputGuard,
        output_guard: OutputGuard,
        grounded_routes: frozenset[Route] = frozenset({Route.POLICY_QA}),
    ) -> None:
        self._router = router
        self._specialists = specialists
        self._input_guard = input_guard
        self._output_guard = output_guard
        self._grounded_routes = grounded_routes

    def handle(self, message: str, user: UserContext) -> AgentAnswer:
        guarded = self._input_guard.check(message)
        trace = [f"input_guard:{r}" for r in guarded.reasons]
        if not guarded.allowed:
            return AgentAnswer(BLOCKED_MESSAGE, route=None, blocked=True, trace=tuple(trace))

        try:
            route = self._router.classify(guarded.text)
            trace.append(f"route:{route.value}")
            specialist = self._specialists.get(route)
            if specialist is None:
                return AgentAnswer(OUT_OF_SCOPE_MESSAGE, route=route, trace=tuple(trace))
            result = specialist.run(guarded.text, user)
        except ContentFilteredError:
            trace.append("content_filter:blocked")
            return AgentAnswer(BLOCKED_MESSAGE, route=None, blocked=True, trace=tuple(trace))

        trace.extend(result.trace)
        text = result.text
        citations: tuple[Citation, ...] = ()
        if route in self._grounded_routes:
            grounding = self._output_guard.check(text, result.contexts)
            trace.extend(f"output_guard:{r}" for r in grounding.reasons)
            text = grounding.text
            citations = tuple(
                Citation(c.chunk_id, c.doc_id, c.title, c.source_url) for c in grounding.cited_chunks
            )
        return AgentAnswer(
            text=text,
            route=route,
            citations=citations,
            contexts=result.contexts,
            trace=tuple(trace),
        )
