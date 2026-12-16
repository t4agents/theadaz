from types import SimpleNamespace

from insurer_ai.agents.models import Route
from insurer_ai.foundry.entitlements import EntitlementSigner, EntitlementVerifier, extract_token
from insurer_ai.foundry.envelope import AnswerMeta, attach_meta
from insurer_ai.foundry.gateway import USER_IDENTITY_HEADER, FoundryAnswerEngine
from insurer_ai.guardrails.messages import UNABLE_MESSAGE
from insurer_ai.identity import UserContext

SECRET = "g" * 40
USER = UserContext("oid-7", frozenset({"adjusters"}))


class FakeResponses:
    def __init__(self, output_text=None, error=None):
        self.output_text, self.error, self.kwargs = output_text, error, None

    def create(self, **kwargs):
        self.kwargs = kwargs
        if self.error:
            raise self.error
        return SimpleNamespace(output_text=self.output_text)


def engine_with(responses):
    return FoundryAnswerEngine(SimpleNamespace(responses=responses), EntitlementSigner(SECRET))


def test_request_carries_signed_entitlement_and_user_header_and_reply_is_parsed():
    meta = AnswerMeta(
        route="policy_qa",
        citations=({"chunk_id": "c-1", "doc_id": "d-1", "title": "T", "source_url": "u"},),
        contexts=({"chunk_id": "c-1", "doc_id": "d-1", "title": "T", "content": "body", "source_url": "u", "score": 0.5},),
        trace=("route:policy_qa",),
    )
    responses = FakeResponses(attach_meta("Answer [c-1]", meta))
    answer = engine_with(responses).handle("question?", USER)

    sent = responses.kwargs
    assert sent["extra_headers"] == {USER_IDENTITY_HEADER: "oid-7"}
    ctx_msg, user_msg = sent["input"]
    assert ctx_msg["role"] == "user"
    assert user_msg == {"role": "user", "content": "question?"}
    assert EntitlementVerifier(SECRET).verify(extract_token(ctx_msg["content"])) == USER

    assert answer.text == "Answer [c-1]"
    assert answer.route is Route.POLICY_QA
    assert [c.chunk_id for c in answer.citations] == ["c-1"]
    assert answer.contexts[0].content == "body"


def test_reply_without_envelope_is_never_shown():
    answer = engine_with(FakeResponses("raw unvalidated model text")).handle("q", USER)
    assert answer.text == UNABLE_MESSAGE
    assert answer.trace == ("foundry:no_envelope",)


def test_platform_errors_fail_closed():
    answer = engine_with(FakeResponses(error=RuntimeError("boom"))).handle("q", USER)
    assert answer.text == UNABLE_MESSAGE
    assert answer.trace == ("foundry:error",)
