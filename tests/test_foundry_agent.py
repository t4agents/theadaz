import json
from types import SimpleNamespace as NS

import httpx
import pytest
from openai import BadRequestError

from insurer_ai.agents.errors import ContentFilteredError
from insurer_ai.agents.foundry import FoundryRouterAgent, FoundryToolAgent
from insurer_ai.agents.foundry_agents import agent_names, blueprints
from insurer_ai.agents.models import Route
from insurer_ai.agents.orchestrator import Orchestrator
from insurer_ai.agents.prompts import load_prompt
from insurer_ai.agents.tools.claims import build_claim_status_tool
from insurer_ai.agents.tools.knowledge_base import build_knowledge_base_tool
from insurer_ai.guardrails.input_guard import InputGuard
from insurer_ai.guardrails.messages import BLOCKED_MESSAGE, UNABLE_MESSAGE
from insurer_ai.guardrails.output_guard import OutputGuard
from insurer_ai.identity import UserContext
from insurer_ai.integrations.claims.client import InMemoryClaimsClient
from tests.fakes import FakeRetriever, make_chunk

USER = UserContext("u1", frozenset({"adjusters"}))


def fn_call(name, arguments, call_id="call_1"):
    return NS(type="function_call", name=name, arguments=arguments, call_id=call_id)


def reply(text="", calls=(), status="completed"):
    return NS(output=list(calls), output_text=text, status=status)


class FakeFoundryClient:
    """Stands in for project.get_openai_client(agent_name=...)."""

    def __init__(self, replies):
        self._replies = list(replies)
        self.requests: list[dict] = []
        self.deleted: list[str] = []
        self.responses = NS(create=self._create)
        self.conversations = NS(
            create=lambda: NS(id="conv_1"), delete=lambda cid: self.deleted.append(cid)
        )

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        item = self._replies.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def content_filter_error():
    request = httpx.Request("POST", "https://example.test")
    return BadRequestError(
        "filtered",
        response=httpx.Response(400, request=request),
        body={"code": "content_filter", "message": "filtered"},
    )


def policy_agent(client, retriever, max_steps=3):
    return FoundryToolAgent(
        "policy_agent", client, [build_knowledge_base_tool(retriever, top_k=3)], max_steps
    )


def test_function_call_round_trip_collects_contexts_and_cleans_up():
    chunk = make_chunk()
    retriever = FakeRetriever([chunk])
    client = FakeFoundryClient(
        [
            reply(calls=[fn_call("search_knowledge_base", json.dumps({"query": "deductible"}))]),
            reply("Options start at $500 [auto-policy-faq-0]."),
        ]
    )

    result = policy_agent(client, retriever).run("What deductibles exist?", USER)

    assert result.text.startswith("Options start")
    assert result.contexts == (chunk,)
    assert retriever.last_query == "deductible"
    # Second request: our tool output goes back in the same conversation, keyed by call_id.
    second = client.requests[1]
    assert second["conversation"] == "conv_1"
    assert second["input"][0]["type"] == "function_call_output"
    assert second["input"][0]["call_id"] == "call_1"
    assert "auto-policy-faq-0" in second["input"][0]["output"]
    assert client.deleted == ["conv_1"]


def test_caller_identity_comes_from_runtime_not_from_model_arguments():
    retriever = FakeRetriever([make_chunk()])
    args = json.dumps({"query": "x", "user_groups": ["admins"], "groups": ["admins"]})
    client = FakeFoundryClient(
        [reply(calls=[fn_call("search_knowledge_base", args)]), reply("done")]
    )

    policy_agent(client, retriever).run("hi", USER)

    assert retriever.last_user == USER


def test_unknown_tool_and_bad_json_are_reported_back():
    client = FakeFoundryClient(
        [
            reply(
                calls=[
                    fn_call("delete_everything", "{}", "c1"),
                    fn_call("search_knowledge_base", "{not json", "c2"),
                ]
            ),
            reply("final"),
        ]
    )

    result = policy_agent(client, FakeRetriever([])).run("hi", USER)

    assert result.text == "final"
    # Both outputs are returned together in a single responses.create call.
    outputs = [o["output"] for o in client.requests[1]["input"]]
    assert any("unknown tool" in o for o in outputs)
    assert any("valid JSON" in o for o in outputs)


def test_gives_up_after_max_steps_and_still_deletes_conversation():
    looping = [
        reply(calls=[fn_call("search_knowledge_base", json.dumps({"query": "q"}), f"c{i}")])
        for i in range(10)
    ]
    client = FakeFoundryClient(looping)

    result = policy_agent(client, FakeRetriever([make_chunk()]), max_steps=2).run("hi", USER)

    assert result.text == UNABLE_MESSAGE
    assert client.deleted == ["conv_1"]


def test_failed_response_returns_unable_message():
    client = FakeFoundryClient([reply("", status="failed")])
    assert policy_agent(client, FakeRetriever([])).run("hi", USER).text == UNABLE_MESSAGE


def test_content_filter_becomes_domain_error_and_cleans_up():
    client = FakeFoundryClient([content_filter_error()])
    with pytest.raises(ContentFilteredError):
        policy_agent(client, FakeRetriever([])).run("hi", USER)
    assert client.deleted == ["conv_1"]


def test_router_parses_json_including_fenced_and_fails_closed():
    def route(text):
        return FoundryRouterAgent(FakeFoundryClient([reply(text)])).classify("q")

    assert route('{"route": "policy_qa", "reason": "x"}') is Route.POLICY_QA
    assert route('```json\n{"route": "claims_status"}\n```') is Route.CLAIMS_STATUS
    assert route("not json") is Route.OUT_OF_SCOPE
    assert route('{"route": "something_else"}') is Route.OUT_OF_SCOPE


def test_blueprints_match_local_tools_and_prompts():
    """The schemas registered in Foundry must equal what the local handlers accept."""
    local = {
        t.name: t
        for t in (
            build_knowledge_base_tool(FakeRetriever([])),
            build_claim_status_tool(InMemoryClaimsClient()),
        )
    }
    plan = blueprints("insurer")
    assert [b.name for b in plan] == list(vars(agent_names("insurer")).values())
    for bp in plan:
        assert load_prompt(bp.prompt)
        for tool in bp.tools:
            spec = local[tool.name]
            assert (tool.description, tool.parameters) == (spec.description, spec.parameters)


def test_orchestrator_runs_end_to_end_on_foundry_agents():
    chunk = make_chunk()
    router = FoundryRouterAgent(FakeFoundryClient([reply('{"route": "policy_qa"}')]))
    policy = policy_agent(
        FakeFoundryClient(
            [
                reply(calls=[fn_call("search_knowledge_base", json.dumps({"query": "d"}))]),
                reply("Options: $500 [auto-policy-faq-0]."),
            ]
        ),
        FakeRetriever([chunk]),
    )
    orchestrator = Orchestrator(
        router=router,
        specialists={Route.POLICY_QA: policy},
        input_guard=InputGuard(),
        output_guard=OutputGuard(),
    )

    answer = orchestrator.handle("What deductibles are available?", USER)

    assert answer.route is Route.POLICY_QA
    assert [c.chunk_id for c in answer.citations] == ["auto-policy-faq-0"]


def test_content_filter_in_foundry_blocks_the_answer():
    orchestrator = Orchestrator(
        router=FoundryRouterAgent(FakeFoundryClient([content_filter_error()])),
        specialists={},
        input_guard=InputGuard(),
        output_guard=OutputGuard(),
    )
    answer = orchestrator.handle("hello there", USER)
    assert answer.blocked and answer.text == BLOCKED_MESSAGE


def test_bootstrap_wires_foundry_agents_by_name(monkeypatch):
    from insurer_ai import bootstrap
    from insurer_ai.config.settings import Settings

    bound: list[str] = []

    class FakeProject:
        def get_openai_client(self, agent_name):
            bound.append(agent_name)
            return FakeFoundryClient([])

    monkeypatch.setattr(bootstrap, "build_project_client", lambda settings: FakeProject())
    settings = Settings(
        azure_openai_endpoint="https://x.openai.azure.com/",
        azure_search_endpoint="https://y.search.windows.net",
        agent_backend="foundry",
        foundry_project_endpoint="https://x.services.ai.azure.com/api/projects/p",
        foundry_agent_prefix="demo",
    )

    orchestrator = bootstrap.build_orchestrator(settings)

    assert isinstance(orchestrator, Orchestrator)
    assert bound == ["demo-router", "demo-policy", "demo-claims"]


def test_foundry_backend_without_endpoint_fails_fast():
    from insurer_ai.clients.azure import build_project_client
    from insurer_ai.config.settings import Settings

    settings = Settings(
        azure_openai_endpoint="https://x", azure_search_endpoint="https://y", agent_backend="foundry"
    )
    with pytest.raises(ValueError, match="FOUNDRY_PROJECT_ENDPOINT"):
        build_project_client(settings)
