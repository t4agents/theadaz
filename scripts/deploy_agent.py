"""Create a new version of the hosted agent in the Foundry project.

Usage (PowerShell):
  $env:FOUNDRY_PROJECT_ENDPOINT = "https://haystacked.services.ai.azure.com/api/projects/haystacked-project"
  $env:AGENT_IMAGE = "<acr>.azurecr.io/insurer-agent:1"
  uv run python scripts/deploy_agent.py

Every other setting the agent needs is read from the same environment variables the app uses
(AZURE_OPENAI_ENDPOINT, AZURE_SEARCH_ENDPOINT, KEY_VAULT_URL, ...) and forwarded to the container.
Secrets are never forwarded: the agent reads them from Key Vault with its own identity.
"""

import os
import sys

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    AgentEndpointProtocol,
    ContainerConfiguration,
    HostedAgentDefinition,
    ProtocolVersionRecord,
)
from azure.identity import DefaultAzureCredential

AGENT_NAME = os.environ.get("FOUNDRY_AGENT_NAME", "insurer-assistant")

# Non-secret settings forwarded to the container (names match insurer_ai.config.settings).
FORWARDED = (
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_API_VERSION",
    "AZURE_OPENAI_CHAT_DEPLOYMENT",
    "AZURE_OPENAI_EMBEDDING_DEPLOYMENT",
    "EMBEDDING_DIMENSIONS",
    "AZURE_SEARCH_ENDPOINT",
    "AZURE_SEARCH_INDEX_NAME",
    "USE_SEMANTIC_RANKER",
    "KEY_VAULT_URL",
    "CLAIMS_BACKEND",
    "CLAIMS_API_BASE_URL",
)


def build_definition(image: str, environment: dict[str, str]) -> HostedAgentDefinition:
    return HostedAgentDefinition(
        protocol_versions=[
            ProtocolVersionRecord(protocol=AgentEndpointProtocol.RESPONSES, version="2.0.0")
        ],
        cpu="1",
        memory="2Gi",
        container_configuration=ContainerConfiguration(image=image),
        environment_variables=environment,
    )


def main() -> int:
    endpoint = os.environ.get("FOUNDRY_PROJECT_ENDPOINT")
    image = os.environ.get("AGENT_IMAGE")
    if not endpoint or not image:
        print("FOUNDRY_PROJECT_ENDPOINT and AGENT_IMAGE are required", file=sys.stderr)
        return 2

    environment = {name: os.environ[name] for name in FORWARDED if os.environ.get(name)}
    missing = [n for n in ("AZURE_OPENAI_ENDPOINT", "AZURE_SEARCH_ENDPOINT", "KEY_VAULT_URL") if n not in environment]
    if missing:
        print(f"Missing required settings: {', '.join(missing)}", file=sys.stderr)
        return 2

    project = AIProjectClient(endpoint=endpoint, credential=DefaultAzureCredential())
    version = project.agents.create_version(
        agent_name=AGENT_NAME, definition=build_definition(image, environment)
    )
    print(f"Created {AGENT_NAME} version {version.version} (status: {getattr(version, 'status', 'n/a')})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
