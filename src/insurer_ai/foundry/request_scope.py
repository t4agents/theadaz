"""Request-scoped state for a hosted agent.

One agent instance serves every caller, so the verified user and the evidence gathered while
answering live in a ContextVar bound per request. Tools read the user from here and never from
model-supplied arguments.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field

from insurer_ai.foundry.errors import ScopeError
from insurer_ai.identity import UserContext
from insurer_ai.retrieval.models import RetrievedChunk

ROUTE_POLICY = "policy_qa"
ROUTE_CLAIMS = "claims_status"


@dataclass
class RequestScope:
    user: UserContext
    routes: set[str] = field(default_factory=set)
    chunks: dict[str, RetrievedChunk] = field(default_factory=dict)
    trace: list[str] = field(default_factory=list)


_current: ContextVar[RequestScope | None] = ContextVar("insurer_request_scope", default=None)


def current_scope() -> RequestScope:
    scope = _current.get()
    if scope is None:
        raise ScopeError("No verified user is bound to this request")
    return scope


@contextmanager
def bind_scope(user: UserContext) -> Iterator[RequestScope]:
    scope = RequestScope(user=user)
    token = _current.set(scope)
    try:
        yield scope
    finally:
        _current.reset(token)
