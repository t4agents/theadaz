"""Factories for the specialist agents the orchestrator routes to."""

from insurer_ai.agents.llm import ChatModel
from insurer_ai.agents.prompts import load_prompt
from insurer_ai.agents.runner import ToolCallingAgent
from insurer_ai.agents.tools.claims import build_claim_status_tool
from insurer_ai.agents.tools.knowledge_base import build_knowledge_base_tool
from insurer_ai.integrations.claims.client import ClaimsClient
from insurer_ai.retrieval.ports import Retriever


def build_policy_agent(model: ChatModel, retriever: Retriever, top_k: int) -> ToolCallingAgent:
    return ToolCallingAgent(
        name="policy_agent",
        system_prompt=load_prompt("policy_agent"),
        model=model,
        tools=[build_knowledge_base_tool(retriever, top_k)],
    )


def build_claims_agent(model: ChatModel, claims_client: ClaimsClient) -> ToolCallingAgent:
    return ToolCallingAgent(
        name="claims_agent",
        system_prompt=load_prompt("claims_agent"),
        model=model,
        tools=[build_claim_status_tool(claims_client)],
    )
