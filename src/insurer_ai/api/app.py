"""Run with: uvicorn insurer_ai.api.app:create_app --factory --reload"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from insurer_ai.agents.orchestrator import Orchestrator
from insurer_ai.api.dependencies import get_orchestrator, get_user
from insurer_ai.api.schemas import ChatRequest, ChatResponse, CitationOut
from insurer_ai.config.loader import get_settings
from insurer_ai.config.settings import Settings
from insurer_ai.identity import UserContext
from insurer_ai.observability import configure_tracing

logger = logging.getLogger("insurer_ai.api")


def _validate_startup_config(settings: Settings) -> None:
    if settings.auth_mode == "dev":
        logger.warning("AUTH_MODE=dev: caller identity is taken from headers. Never expose this.")
        return
    if not settings.entra_tenant_id or not settings.entra_api_client_id:
        raise RuntimeError("AUTH_MODE=entra requires ENTRA_TENANT_ID and ENTRA_API_CLIENT_ID")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        _validate_startup_config(settings)  # fail fast on a misconfigured deployment
        configure_tracing(settings)
        get_orchestrator()  # build Azure clients once, before the first request
        yield

    app = FastAPI(title="Insurer AI demo", lifespan=lifespan)

    origins = settings.cors_origins()
    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type"],
        )

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/chat", response_model=ChatResponse)
    def chat(
        request: ChatRequest,
        user: UserContext = Depends(get_user),
        orchestrator: Orchestrator = Depends(get_orchestrator),
    ) -> ChatResponse:
        answer = orchestrator.handle(request.message, user)
        return ChatResponse(
            answer=answer.text,
            route=answer.route.value if answer.route else None,
            blocked=answer.blocked,
            citations=[CitationOut(**vars(c)) for c in answer.citations],
            trace=list(answer.trace),
        )

    return app
