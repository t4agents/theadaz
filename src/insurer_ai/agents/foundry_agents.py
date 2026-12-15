"""What lives in the Foundry project: agent names, prompts and tool schemas.

Pure data, no SDK. scripts/create_agents.py turns these into agent versions, and a unit test pins
the schemas here to the handlers we execute locally so the two cannot drift apart.
"""

from dataclasses import dataclass
from typing import Any

from insurer_ai.agents.tools import claims, knowledge_base


@dataclass(frozen=True)
class ToolSchema:
    name: str
    description: str
    parameters: dict[str, Any]


@dataclass(frozen=True)
class AgentBlueprint:
    name: str  # agent name in the Foundry project
    prompt: str  # file in agents/prompts/ (without .md)
    tools: tuple[ToolSchema, ...] = ()


@dataclass(frozen=True)
class FoundryAgentNames:
    router: str
    policy: str
    claims: str


def agent_names(prefix: str) -> FoundryAgentNames:
    return FoundryAgentNames(f"{prefix}-router", f"{prefix}-policy", f"{prefix}-claims")


def blueprints(prefix: str) -> list[AgentBlueprint]:
    names = agent_names(prefix)
    return [
        AgentBlueprint(names.router, "router"),
        AgentBlueprint(
            names.policy,
            "policy_agent",
            (
                ToolSchema(
                    knowledge_base.NAME, knowledge_base.DESCRIPTION, knowledge_base.PARAMETERS
                ),
            ),
        ),
        AgentBlueprint(
            names.claims,
            "claims_agent",
            (ToolSchema(claims.NAME, claims.DESCRIPTION, claims.PARAMETERS),),
        ),
    ]
