"""Run with: python -m insurer_ai.mcp_server"""

import uvicorn

from insurer_ai.bootstrap import build_retriever
from insurer_ai.clients.azure import build_openai_client
from insurer_ai.config.loader import get_settings
from insurer_ai.identity import UserContext
from insurer_ai.mcp_server.server import create_server


def main() -> None:
    settings = get_settings()
    groups = frozenset(g.strip() for g in settings.mcp_user_groups.split(",") if g.strip())
    user = UserContext(user_id=settings.mcp_user_id, groups=groups)
    retriever = build_retriever(settings, build_openai_client(settings))
    server = create_server(retriever, user, settings.retrieval_top_k)

    if settings.mcp_transport == "stdio":
        server.run("stdio")
        return

    # stateless_http: no per-session state, so any replica can serve any request.
    # host is passed explicitly so DNS-rebinding protection is not auto-enabled for a
    # non-localhost bind address behind the Container Apps internal ingress.
    app = server.streamable_http_app(stateless_http=True, host=settings.mcp_host)
    uvicorn.run(app, host=settings.mcp_host, port=settings.mcp_port)


if __name__ == "__main__":
    main()
