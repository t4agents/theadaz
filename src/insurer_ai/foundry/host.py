"""Hosted-agent entrypoint: `python -m insurer_ai.foundry` (container listens on port 8088)."""

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient, ResponsesHostServer
from azure.identity import DefaultAzureCredential

from insurer_ai.bootstrap import build_claims_client, build_retriever
from insurer_ai.clients.azure import build_openai_client
from insurer_ai.config.loader import get_settings
from insurer_ai.config.settings import Settings
from insurer_ai.foundry.agents import build_assistant
from insurer_ai.foundry.entitlements import EntitlementVerifier


def build_agent(settings: Settings) -> Agent:
    if not settings.foundry_project_endpoint:
        raise RuntimeError("FOUNDRY_PROJECT_ENDPOINT is not set")
    if settings.agent_entitlement_secret is None:
        raise RuntimeError("agent-entitlement-secret is not configured (env or Key Vault)")

    client = FoundryChatClient(
        project_endpoint=settings.foundry_project_endpoint,
        model=settings.azure_openai_chat_deployment,
        credential=DefaultAzureCredential(),
    )
    return build_assistant(
        client,
        retriever=build_retriever(settings, build_openai_client(settings)),
        claims_client=build_claims_client(settings),
        verifier=EntitlementVerifier(settings.agent_entitlement_secret.get_secret_value()),
        top_k=settings.retrieval_top_k,
    )


def main() -> None:
    ResponsesHostServer(build_agent(get_settings())).run()


if __name__ == "__main__":
    main()
