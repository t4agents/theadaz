"""Multi-agent graph for the hosted agent: an orchestrator that delegates to two specialists."""

from typing import Any

from agent_framework import Agent, FunctionTool, tool

from insurer_ai.agents.prompts import load_prompt
from insurer_ai.agents.tools.claims import build_claim_status_tool
from insurer_ai.agents.tools.knowledge_base import build_knowledge_base_tool
from insurer_ai.foundry.entitlements import EntitlementVerifier
from insurer_ai.foundry.middleware import UserScopeMiddleware
from insurer_ai.foundry.request_scope import ROUTE_CLAIMS, ROUTE_POLICY, current_scope
from insurer_ai.foundry.tools import to_function_tool
from insurer_ai.guardrails.input_guard import InputGuard
from insurer_ai.guardrails.output_guard import OutputGuard
from insurer_ai.integrations.claims.client import ClaimsClient
from insurer_ai.retrieval.ports import Retriever

_QUESTION_SCHEMA = {
    "type": "object",
    "properties": {"question": {"type": "string", "description": "The customer's question"}},
    "required": ["question"],
}


def _delegate_tool(*, name: str, description: str, specialist: Agent, route: str) -> FunctionTool:
    async def _ask(question: str) -> str:
        scope = current_scope()
        scope.routes.add(route)
        scope.trace.append(f"route:{route}")
        response = await specialist.run(question)
        return response.text

    return tool(
        _ask,
        name=name,
        description=description,
        schema=_QUESTION_SCHEMA,
        approval_mode="never_require",
    )


def build_assistant(
    client: Any,
    *,
    retriever: Retriever,
    claims_client: ClaimsClient,
    verifier: EntitlementVerifier,
    top_k: int = 5,
) -> Agent:
    policy = Agent(
        client,
        instructions=load_prompt("policy_agent"),
        name="policy-specialist",
        tools=[to_function_tool(build_knowledge_base_tool(retriever, top_k))],
    )
    claims = Agent(
        client,
        instructions=load_prompt("claims_agent"),
        name="claims-specialist",
        tools=[to_function_tool(build_claim_status_tool(claims_client))],
    )
    return Agent(
        client,
        instructions=load_prompt("orchestrator"),
        name="insurer-assistant",
        tools=[
            _delegate_tool(
                name="ask_policy_specialist",
                description="Answer questions about products, coverage, procedures and guidelines.",
                specialist=policy,
                route=ROUTE_POLICY,
            ),
            _delegate_tool(
                name="ask_claims_specialist",
                description="Answer questions about the status of one of the customer's claims.",
                specialist=claims,
                route=ROUTE_CLAIMS,
            ),
        ],
        middleware=[UserScopeMiddleware(verifier, InputGuard(), OutputGuard())],
    )
