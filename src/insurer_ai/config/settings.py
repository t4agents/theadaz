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

    # MCP server identity (demo stand-in)
    mcp_user_id: str = "mcp-user"
    mcp_user_groups: str = "public"
    mcp_transport: Literal["stdio", "streamable-http"] = "stdio"
