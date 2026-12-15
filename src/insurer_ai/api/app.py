"""Run with: uvicorn insurer_ai.api.app:app --reload"""

from fastapi import Depends, FastAPI

from insurer_ai.agents.orchestrator import Orchestrator
from insurer_ai.api.dependencies import get_orchestrator, get_user
from insurer_ai.api.schemas import ChatRequest, ChatResponse, CitationOut
from insurer_ai.identity import UserContext


def create_app() -> FastAPI:
    app = FastAPI(title="Insurer AI demo")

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


app = create_app()
