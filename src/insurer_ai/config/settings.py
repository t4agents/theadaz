"""Typed application settings. Pure data: no I/O besides reading env vars."""

from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Azure OpenAI
    azure_openai_endpoint: str
    azure_openai_api_key: SecretStr | None = None
    azure_openai_api_version: str = "2024-10-21"
    azure_openai_chat_deployment: str = "gpt-4o"
    azure_openai_embedding_deployment: str = "text-embedding-3-small"
    azure_openai_judge_deployment: str | None = None
    embedding_dimensions: int = 1536

    # Azure AI Search
    azure_search_endpoint: str
    azure_search_api_key: SecretStr | None = None
    azure_search_index_name: str = "insurer-kb"
    use_semantic_ranker: bool = False

    # Key Vault (optional): fills secrets that were not provided via env
    key_vault_url: str | None = None

    # Retrieval / ingestion
    retrieval_top_k: int = 5
    chunk_max_chars: int = 1200
    chunk_overlap_chars: int = 150

    # Claims integration
    claims_backend: Literal["memory", "http"] = "memory"
    claims_api_base_url: str | None = None
    claims_api_key: SecretStr | None = None
    claims_api_key_header: str = "x-apikey"

    # MCP server identity (demo stand-in) and network binding
    mcp_user_id: str = "mcp-user"
    mcp_user_groups: str = "public"
    mcp_transport: Literal["stdio", "streamable-http"] = "stdio"
    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8000

    # API authentication. "entra" validates Entra ID access tokens; "dev" trusts
    # X-User-Id / X-User-Groups headers and must never be used on a public endpoint.
    auth_mode: Literal["entra", "dev"] = "entra"
    entra_tenant_id: str | None = None
    entra_api_client_id: str | None = None
    entra_required_scope: str = "access_as_user"
    cors_allow_origins: str = ""  # comma-separated browser origins allowed to call the API

    # Foundry hosted agent. agent_backend "local" runs the in-process orchestrator;
    # "foundry" makes the API a thin gateway in front of the hosted agent.
    agent_backend: Literal["local", "foundry"] = "local"
    foundry_project_endpoint: str | None = None
    foundry_agent_name: str = "insurer-assistant"
    agent_entitlement_secret: SecretStr | None = None

    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_allow_origins.split(",") if o.strip()]
