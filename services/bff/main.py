import logging
import os
import re
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlsplit

import jwt
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

logger = logging.getLogger("insurer_bff")
_GROUP_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


@dataclass(frozen=True)
class BffSettings:
    entra_tenant_id: str
    entra_api_client_id: str
    cors_allowed_origins: tuple[str, ...]

    @classmethod
    def from_env(cls) -> "BffSettings":
        required = ("ENTRA_TENANT_ID", "ENTRA_API_CLIENT_ID", "CORS_ALLOWED_ORIGINS")
        missing = [name for name in required if not os.environ.get(name)]
        if missing:
            raise RuntimeError(f"Missing required BFF settings: {', '.join(missing)}")

        origins = tuple(
            origin.strip()
            for origin in os.environ["CORS_ALLOWED_ORIGINS"].split(",")
            if origin.strip()
        )
        if not origins:
            raise RuntimeError("CORS_ALLOWED_ORIGINS must contain at least one HTTPS origin")
        for origin in origins:
            _validate_cloud_url(origin, "CORS_ALLOWED_ORIGINS origin")

        return cls(
            entra_tenant_id=os.environ["ENTRA_TENANT_ID"],
            entra_api_client_id=os.environ["ENTRA_API_CLIENT_ID"],
            cors_allowed_origins=origins,
        )


def _validate_cloud_url(value: str, setting: str) -> None:
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.netloc or parsed.path not in ("", "/"):
        raise RuntimeError(f"{setting} must be an HTTPS origin")
    if parsed.hostname in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError(f"{setting} must not use a local address")


class SigningKeyProvider(Protocol):
    def get_signing_key_from_jwt(self, token: str) -> Any: ...


class EntraTokenValidator:
    def __init__(
        self,
        tenant_id: str,
        api_client_id: str,
        jwks_client: SigningKeyProvider | None = None,
    ) -> None:
        self._audiences = [api_client_id, f"api://{api_client_id}"]
        self._issuers = [
            f"https://login.microsoftonline.com/{tenant_id}/v2.0",
            f"https://sts.windows.net/{tenant_id}/",
        ]
        self._jwks = jwks_client or jwt.PyJWKClient(
            f"https://login.microsoftonline.com/{tenant_id}/discovery/v2.0/keys"
        )

    def validate(self, token: str) -> None:
        try:
            signing_key = self._jwks.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token,
                signing_key,
                algorithms=["RS256"],
                audience=self._audiences,
                issuer=self._issuers,
                leeway=60,
                options={"require": ["exp", "iss", "aud"]},
            )
        except jwt.PyJWTError as exc:
            raise ValueError("Invalid or expired access token") from exc

        if "access_as_user" not in str(claims.get("scp", "")).split():
            raise ValueError("Access token is missing the required API scope")
        if not claims.get("oid") and not claims.get("sub"):
            raise ValueError("Access token has no user identity")

        roles = claims.get("roles") or []
        if not isinstance(roles, list) or any(
            not isinstance(role, str) or not _GROUP_PATTERN.fullmatch(role) for role in roles
        ):
            raise ValueError("Access token contains an invalid role")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)


class Citation(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    source_url: str


class ChatResponse(BaseModel):
    answer: str
    route: str | None
    blocked: bool
    citations: list[Citation]
    trace: list[str]


def _access_token(request: Request) -> str:
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=401,
            detail="Missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        request.app.state.token_validator.validate(token)
    except ValueError as exc:
        logger.warning("Rejected Entra access token: %s", exc)
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    return token


def create_app(
    settings: BffSettings | None = None,
    *,
    jwks_client: SigningKeyProvider | None = None,
) -> FastAPI:
    settings = settings or BffSettings.from_env()
    token_validator = EntraTokenValidator(
        settings.entra_tenant_id, settings.entra_api_client_id, jwks_client
    )

    app = FastAPI(title="Insurer BFF")
    app.state.token_validator = token_validator
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_allowed_origins),
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/chat", response_model=ChatResponse)
    def chat(
        body: ChatRequest,
        _: str = Depends(_access_token),
    ) -> ChatResponse:
        return ChatResponse(
            answer=(
                "This is a temporary hard-coded BFF response. Agent integration is the next step."
            ),
            route=None,
            blocked=False,
            citations=[],
            trace=["bff:stub"],
        )

    return app
