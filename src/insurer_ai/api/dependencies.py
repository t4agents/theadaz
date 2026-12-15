from functools import lru_cache

from fastapi import Header, HTTPException

from insurer_ai.agents.orchestrator import Orchestrator
from insurer_ai.bootstrap import build_orchestrator
from insurer_ai.config.loader import get_settings
from insurer_ai.identity import UserContext, validate_group


@lru_cache
def get_orchestrator() -> Orchestrator:
    return build_orchestrator(get_settings())


def get_user(
    x_user_id: str = Header(...),
    x_user_groups: str = Header(default=""),
) -> UserContext:
    """Demo stand-in for authentication.

    In production, validate the Entra ID bearer token and take user id and group claims
    from it. Never trust caller-supplied headers behind a public endpoint.
    """
    try:
        groups = frozenset(validate_group(g.strip()) for g in x_user_groups.split(",") if g.strip())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return UserContext(user_id=x_user_id, groups=groups)
