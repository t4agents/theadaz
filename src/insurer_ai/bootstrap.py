"""Composition root: the only module that wires concrete implementations together."""

from pathlib import Path

from azure.search.documents import SearchClient
from openai import AzureOpenAI

from insurer_ai.agents.llm import AzureChatModel
from insurer_ai.agents.models import Route
from insurer_ai.agents.orchestrator import Orchestrator
from insurer_ai.agents.ports import AnswerEngine
from insurer_ai.agents.prompts import load_prompt
from insurer_ai.agents.router import RouterAgent
from insurer_ai.agents.specialists import build_claims_agent, build_policy_agent
from insurer_ai.clients.azure import (
    build_openai_client,
    build_search_client,
    build_search_index_client,
)
from insurer_ai.config.settings import Settings
from insurer_ai.embeddings import AzureOpenAIEmbedder
from insurer_ai.evaluation.judge import LLMJudge
from insurer_ai.guardrails.input_guard import InputGuard
from insurer_ai.guardrails.output_guard import OutputGuard
from insurer_ai.ingestion.chunker import MarkdownChunker
from insurer_ai.ingestion.indexer import SearchIndexer
from insurer_ai.ingestion.loaders import MarkdownDirectoryLoader
from insurer_ai.ingestion.pipeline import IngestionPipeline
from insurer_ai.integrations.claims.client import (
    ClaimsClient,
    HttpClaimsClient,
    InMemoryClaimsClient,
)
from insurer_ai.retrieval.hybrid import HybridRetriever
from insurer_ai.retrieval.index_schema import build_index


def build_embedder(settings: Settings, openai_client: AzureOpenAI) -> AzureOpenAIEmbedder:
    return AzureOpenAIEmbedder(
        openai_client,
        settings.azure_openai_embedding_deployment,
        dimensions=settings.embedding_dimensions,
    )


def build_retriever(
    settings: Settings, openai_client: AzureOpenAI, search_client: SearchClient | None = None
) -> HybridRetriever:
    return HybridRetriever(
        client=search_client or build_search_client(settings),
        embedder=build_embedder(settings, openai_client),
        default_top_k=settings.retrieval_top_k,
        use_semantic=settings.use_semantic_ranker,
    )


def build_claims_client(settings: Settings) -> ClaimsClient:
    if settings.claims_backend == "http":
        if not settings.claims_api_base_url or not settings.claims_api_key:
            raise ValueError("CLAIMS_API_BASE_URL and CLAIMS_API_KEY are required for http backend")
        return HttpClaimsClient(
            settings.claims_api_base_url,
            settings.claims_api_key.get_secret_value(),
            settings.claims_api_key_header,
        )
    return InMemoryClaimsClient()


def build_orchestrator(settings: Settings) -> Orchestrator:
    openai_client = build_openai_client(settings)
    model = AzureChatModel(openai_client, settings.azure_openai_chat_deployment)
    retriever = build_retriever(settings, openai_client)
    return Orchestrator(
        router=RouterAgent(model, load_prompt("router")),
        specialists={
            Route.POLICY_QA: build_policy_agent(model, retriever, settings.retrieval_top_k),
            Route.CLAIMS_STATUS: build_claims_agent(model, build_claims_client(settings)),
        },
        input_guard=InputGuard(),
        output_guard=OutputGuard(),
    )


def build_judge(settings: Settings) -> LLMJudge:
    deployment = settings.azure_openai_judge_deployment or settings.azure_openai_chat_deployment
    return LLMJudge(AzureChatModel(build_openai_client(settings), deployment))


def build_ingestion_pipeline(settings: Settings, docs_dir: Path) -> IngestionPipeline:
    openai_client = build_openai_client(settings)
    index = build_index(
        settings.azure_search_index_name, settings.embedding_dimensions, settings.use_semantic_ranker
    )
    return IngestionPipeline(
        loader=MarkdownDirectoryLoader(docs_dir),
        chunker=MarkdownChunker(settings.chunk_max_chars, settings.chunk_overlap_chars),
        embedder=build_embedder(settings, openai_client),
        indexer=SearchIndexer(
            index_client=build_search_index_client(settings),
            search_client=build_search_client(settings),
            index_definition=index,
        ),
    )


def build_foundry_engine(settings: Settings) -> AnswerEngine:
    # Imported lazily: the Foundry SDKs live in the optional "agent" extra.
    from azure.ai.projects import AIProjectClient
    from azure.identity import DefaultAzureCredential

    from insurer_ai.foundry.entitlements import EntitlementSigner
    from insurer_ai.foundry.gateway import FoundryAnswerEngine

    if not settings.foundry_project_endpoint:
        raise ValueError("FOUNDRY_PROJECT_ENDPOINT is required when AGENT_BACKEND=foundry")
    if settings.agent_entitlement_secret is None:
        raise ValueError("agent-entitlement-secret is required when AGENT_BACKEND=foundry")
    project = AIProjectClient(
        endpoint=settings.foundry_project_endpoint, credential=DefaultAzureCredential()
    )
    return FoundryAnswerEngine(
        project.get_openai_client(agent_name=settings.foundry_agent_name),
        EntitlementSigner(settings.agent_entitlement_secret.get_secret_value()),
    )


def build_engine(settings: Settings) -> AnswerEngine:
    """The answering backend selected by AGENT_BACKEND."""
    if settings.agent_backend == "foundry":
        return build_foundry_engine(settings)
    return build_orchestrator(settings)
