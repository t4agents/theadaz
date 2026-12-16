"""BFF-side client for the hosted agent: signs the caller's entitlements and parses the reply."""

import logging
from typing import Any

from insurer_ai.agents.models import AgentAnswer, Citation, Route
from insurer_ai.foundry.entitlements import EntitlementSigner, to_message_text
from insurer_ai.foundry.envelope import split_meta
from insurer_ai.guardrails.messages import UNABLE_MESSAGE
from insurer_ai.identity import UserContext
from insurer_ai.retrieval.models import RetrievedChunk

logger = logging.getLogger("insurer_ai.foundry")

USER_IDENTITY_HEADER = "x-ms-user-identity"


class FoundryAnswerEngine:
    """AnswerEngine backed by a Foundry hosted agent.

    `openai_client` is the client returned by `AIProjectClient.get_openai_client(agent_name=...)`.
    The calling identity (the API's managed identity) needs the Foundry Agent Consumer role and the
    UserIdentityImpersonation data action on the agent so the platform isolates sessions per user.
    """

    def __init__(self, openai_client: Any, signer: EntitlementSigner) -> None:
        self._client = openai_client
        self._signer = signer

    def handle(self, message: str, user: UserContext) -> AgentAnswer:
        entitlement = self._signer.issue(user)
        try:
            response = self._client.responses.create(
                input=[
                    # The hosted Responses endpoint accepts only user-role input items; the agent's
                    # middleware strips this item before any model sees it.
                    {"role": "user", "content": to_message_text(entitlement)},
                    {"role": "user", "content": message},
                ],
                extra_headers={USER_IDENTITY_HEADER: user.user_id},
            )
            raw_text = response.output_text
        except Exception:  # noqa: BLE001 - any transport/platform failure must fail closed
            logger.exception("Foundry agent invocation failed")
            return AgentAnswer(UNABLE_MESSAGE, route=None, trace=("foundry:error",))

        answer, meta = split_meta(raw_text)
        if meta is None:
            # No envelope means the text did not pass through our middleware: never show it.
            logger.error("Foundry agent reply had no metadata envelope")
            return AgentAnswer(UNABLE_MESSAGE, route=None, trace=("foundry:no_envelope",))

        return AgentAnswer(
            text=answer,
            route=_route(meta.route),
            blocked=meta.blocked,
            citations=tuple(
                Citation(c["chunk_id"], c["doc_id"], c["title"], c["source_url"])
                for c in meta.citations
            ),
            contexts=tuple(
                RetrievedChunk(
                    chunk_id=str(c.get("chunk_id", "")),
                    doc_id=str(c.get("doc_id", "")),
                    title=str(c.get("title", "")),
                    content=str(c.get("content", "")),
                    source_url=str(c.get("source_url", "")),
                    score=float(c.get("score", 0.0)),
                )
                for c in meta.contexts
            ),
            trace=meta.trace,
        )


def _route(value: str | None) -> Route | None:
    try:
        return Route(value) if value else None
    except ValueError:
        return None
