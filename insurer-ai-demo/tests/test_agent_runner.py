import json

from insurer_ai.agents.runner import ToolCallingAgent
from insurer_ai.agents.tools.knowledge_base import build_knowledge_base_tool
from insurer_ai.guardrails.messages import UNABLE_MESSAGE
from insurer_ai.identity import UserContext
from tests.fakes import FakeRetriever, ScriptedChatModel, make_chunk, text_reply, tool_call_reply

USER = UserContext("u1", frozenset({"adjusters"}))


def make_agent(model, retriever):
    return ToolCallingAgent(
        name="policy_agent",
        system_prompt="system",
        model=model,
        tools=[build_knowledge_base_tool(retriever, top_k=3)],
        max_steps=3,
    )


def test_agent_calls_tool_then_answers_and_collects_contexts():
    chunk = make_chunk()
    retriever = FakeRetriever([chunk])
    model = ScriptedChatModel(
        [
            tool_call_reply("search_knowledge_base", json.dumps({"query": "deductible"})),
            text_reply("Options start at $500 [auto-policy-faq-0]."),
        ]
    )

    result = make_agent(model, retriever).run("What deductibles exist?", USER)

    assert result.text.startswith("Options start")
    assert result.contexts == (chunk,)
    assert retriever.last_query == "deductible"
    # The tool message sent back to the model carries the chunk id for citation.
    tool_message = model.calls[1]["messages"][-1]
    assert tool_message["role"] == "tool"
    assert "auto-policy-faq-0" in tool_message["content"]


def test_caller_identity_comes_from_runtime_not_from_model_arguments():
    retriever = FakeRetriever([make_chunk()])
    model = ScriptedChatModel(
        [
            tool_call_reply(
                "search_knowledge_base",
                json.dumps({"query": "x", "user_groups": ["admins"], "groups": ["admins"]}),
            ),
            text_reply("done"),
        ]
    )

    make_agent(model, retriever).run("hi", USER)

    assert retriever.last_user == USER


def test_unknown_tool_and_bad_json_are_reported_back_to_the_model():
    model = ScriptedChatModel(
        [
            tool_call_reply("delete_everything", "{}", "c1"),
            tool_call_reply("search_knowledge_base", "{not json", "c2"),
            text_reply("final"),
        ]
    )

    result = make_agent(model, FakeRetriever([])).run("hi", USER)

    assert result.text == "final"
    errors = [m["content"] for m in model.calls[-1]["messages"] if m["role"] == "tool"]
    assert any("unknown tool" in e for e in errors)
    assert any("valid JSON" in e for e in errors)


def test_agent_gives_up_after_max_steps():
    model = ScriptedChatModel(
        [tool_call_reply("search_knowledge_base", json.dumps({"query": "q"}), f"c{i}") for i in range(3)]
    )
    result = make_agent(model, FakeRetriever([make_chunk()])).run("hi", USER)
    assert result.text == UNABLE_MESSAGE
