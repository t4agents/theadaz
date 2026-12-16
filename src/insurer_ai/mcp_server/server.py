"""MCP server exposing the permission-aware knowledge base search as a tool.

Any MCP client (Foundry agent, Copilot Studio, Claude Desktop, ...) can call it. The caller
identity is fixed per server process here; a real deployment would derive it from the
authenticated MCP session, and this server should only be reachable on a private network.
"""

from mcp.server.mcpserver import MCPServer

from insurer_ai.identity import UserContext
from insurer_ai.retrieval.formatting import chunks_to_payload
from insurer_ai.retrieval.ports import Retriever


def create_server(retriever: Retriever, user: UserContext, default_top_k: int = 5) -> MCPServer:
    server = MCPServer("insurer-knowledge-base")

    @server.tool()
    def search_knowledge_base(query: str, top_k: int = default_top_k) -> list[dict]:
        """Search the insurer's approved knowledge base. Results are limited to documents
        the configured caller is allowed to read. Cite results by chunk_id."""
        bounded_k = max(1, min(top_k, 10))
        return chunks_to_payload(retriever.search(query, user, top_k=bounded_k))

    return server
