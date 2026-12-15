"""Composition root: the only module that wires concrete implementations together."""

from pathlib import Path

from azure.search.documents import SearchClient
from openai import AzureOpenAI

from insurer_ai.agents.foundry import FoundryRouterAgent, FoundryToolAgent
from insurer_ai.agents.foundry_agents import agent_names
from insurer_ai.agents.llm import AzureChatModel
from insurer_ai.agents.models import Route
from insurer_ai.agents.orchestrator import Orchestrator
from insurer_ai.agents.prompts import load_prompt
from insurer_ai.agents.router import RouterAgent
from insurer_ai.agents.specialists import build_claims_agent, build_policy_agent
from insurer_ai.agents.tools.claims import build_claim_status_tool
from insurer_ai.agents.tools.knowledge_base import build_knowledge_base_tool
from insurer_ai.clients.azure import (
    build_openai_client,
    build_project_client,
    build_search_client,
    build_search_index_client,
)
from insurer_ai.config.settings import Settings
from insurer_ai.embeddings import AzureOpenAIEmbedder
from insurer_ai.evaluation.azure_ai_evaluators import AzureAIEvaluationJudge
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

JudgeProtocol = LLMJudge | AzureAIEvaluationJudge  # both satisfy evaluation.models.Judge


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
    openai_client = build_openai_client(settings)  # embeddings for retrieval, and the local backend
    retriever = build_retriever(settings, openai_client)
    claims_client = build_claims_client(settings)
    if settings.agent_backend == "foundry":
        router, specialists = _foundry_agents(settings, retriever, claims_client)
    else:
        model = AzureChatModel(openai_client, settings.azure_openai_chat_deployment)
        router = RouterAgent(model, load_prompt("router"))
        specialists = {
            Route.POLICY_QA: build_policy_agent(model, retriever, settings.retrieval_top_k),
            Route.CLAIMS_STATUS: build_claims_agent(model, claims_client),
        }
    return Orchestrator(
        router=router,
        specialists=specialists,
        input_guard=InputGuard(),
        output_guard=OutputGuard(),
    )


def _foundry_agents(settings: Settings, retriever: HybridRetriever, claims_client: ClaimsClient):
    """Agents are defined in the Foundry project; tool handlers still run here, with our identity."""
    project = build_project_client(settings)
    names = agent_names(settings.foundry_agent_prefix)
    router = FoundryRouterAgent(project.get_openai_client(agent_name=names.router))
    specialists = {
        Route.POLICY_QA: FoundryToolAgent(
            "policy_agent",
            project.get_openai_client(agent_name=names.policy),
            [build_knowledge_base_tool(retriever, settings.retrieval_top_k)],
        ),
        Route.CLAIMS_STATUS: FoundryToolAgent(
            "claims_agent",
            project.get_openai_client(agent_name=names.claims),
            [build_claim_status_tool(claims_client)],
        ),
    }
    return router, specialists


def build_judge(settings: Settings) -> JudgeProtocol:
    deployment = settings.azure_openai_judge_deployment or settings.azure_openai_chat_deployment
    if settings.eval_judge == "azure_ai_evaluation":
        return _build_azure_ai_evaluation_judge(settings, deployment)
    return LLMJudge(AzureChatModel(build_openai_client(settings), deployment))


def _build_azure_ai_evaluation_judge(settings: Settings, deployment: str) -> AzureAIEvaluationJudge:
    from azure.ai.evaluation import GroundednessEvaluator, RelevanceEvaluator
    from azure.identity import DefaultAzureCredential

    model_config: dict[str, str] = {
        "azure_endpoint": settings.azure_openai_endpoint,
        "azure_deployment": deployment,
        "api_version": settings.azure_openai_api_version,
    }
    if settings.azure_openai_api_key:
        model_config["api_key"] = settings.azure_openai_api_key.get_secret_value()
    credential = DefaultAzureCredential()
    return AzureAIEvaluationJudge(
        GroundednessEvaluator(model_config, credential=credential),
        RelevanceEvaluator(model_config, credential=credential),
    )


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
