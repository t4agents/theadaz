import logging
from functools import lru_cache

from fastapi import Depends, HTTPException, Request

from insurer_ai.agents.orchestrator import Orchestrator
from insurer_ai.auth.entra import EntraTokenValidator
from insurer_ai.auth.errors import AuthError
from insurer_ai.bootstrap import build_orchestrator
from insurer_ai.config.loader import get_settings
from insurer_ai.config.settings import Settings
from insurer_ai.identity import UserContext, validate_group

logger = logging.getLogger("insurer_ai.api")


@lru_cache
def get_orchestrator() -> Orchestrator:
    return build_orchestrator(get_settings())


@lru_cache
def _entra_validator(tenant_id: str, api_client_id: str, scope: str) -> EntraTokenValidator:
    return EntraTokenValidator(tenant_id, api_client_id, scope)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=401, detail=detail, headers={"WWW-Authenticate": "Bearer"}
    )


def _user_from_bearer_token(request: Request, settings: Settings) -> UserContext:
    if not settings.entra_tenant_id or not settings.entra_api_client_id:
        raise HTTPException(status_code=500, detail="Authentication is not configured")
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise _unauthorized("Missing bearer token")
    validator = _entra_validator(
        settings.entra_tenant_id, settings.entra_api_client_id, settings.entra_required_scope
    )
    try:
        return validator.validate(token)
    except AuthError as exc:
        # The reason goes to the logs for troubleshooting; the caller only sees a generic message.
        logger.warning("Rejected bearer token: %s", exc)
        raise _unauthorized("Invalid or expired token") from exc


def _user_from_dev_headers(request: Request) -> UserContext:
    user_id = request.headers.get("x-user-id")
    if not user_id:
        raise HTTPException(status_code=400, detail="X-User-Id header required in dev mode")
    raw_groups = request.headers.get("x-user-groups", "")
    try:
        groups = frozenset(validate_group(g.strip()) for g in raw_groups.split(",") if g.strip())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return UserContext(user_id=user_id, groups=groups)


def get_user(request: Request, settings: Settings = Depends(get_settings)) -> UserContext:
    if settings.auth_mode == "dev":
        return _user_from_dev_headers(request)
    return _user_from_bearer_token(request, settings)
