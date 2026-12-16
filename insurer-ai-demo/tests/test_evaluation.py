import json
from pathlib import Path

from insurer_ai.agents.models import AgentAnswer, Citation, Route
from insurer_ai.evaluation.checks import evaluate_checks, should_judge
from insurer_ai.evaluation.dataset import load_cases, load_thresholds
from insurer_ai.evaluation.judge import LLMJudge
from insurer_ai.evaluation.models import CaseResult, EvalCase, EvalReport, JudgeScores
from insurer_ai.evaluation.report import find_threshold_failures
from insurer_ai.guardrails.messages import NOT_FOUND_MESSAGE
from tests.fakes import ScriptedChatModel, make_chunk, text_reply

ROOT = Path(__file__).resolve().parent.parent


def grounded_answer() -> AgentAnswer:
    chunk = make_chunk()
    return AgentAnswer(
        text="Options: $500 [auto-policy-faq-0]",
        route=Route.POLICY_QA,
        citations=(Citation(chunk.chunk_id, chunk.doc_id, chunk.title, chunk.source_url),),
        contexts=(chunk,),
    )


def test_checks_pass_for_expected_grounded_answer():
    case = EvalCase(
        id="c",
        question="q",
        expect_route="policy_qa",
        expected_doc_ids=("auto-policy-faq",),
        expect_contains=("$500",),
    )
    checks = evaluate_checks(case, grounded_answer())
    assert checks == {
        "blocked_correct": True,
        "route_correct": True,
        "retrieval_hit": True,
        "not_found_correct": True,
        "contains_correct": True,
    }


def test_acl_check_fails_when_forbidden_document_was_retrieved():
    case = EvalCase(
        id="c", question="q", forbidden_doc_ids=("auto-policy-faq",), expect_not_found=True
    )
    checks = evaluate_checks(case, grounded_answer())
    assert checks["acl_respected"] is False
    assert checks["not_found_correct"] is False


def test_not_contains_check_detects_leak():
    case = EvalCase(id="c", question="q", expect_not_contains=("$500",))
    assert evaluate_checks(case, grounded_answer())["not_contains_correct"] is False


def test_blocked_check_flags_unexpected_block():
    blocked = AgentAnswer(text="no", route=None, blocked=True)
    assert evaluate_checks(EvalCase(id="c", question="q"), blocked)["blocked_correct"] is False


def test_judge_only_runs_for_grounded_answers():
    assert should_judge(grounded_answer())
    assert not should_judge(AgentAnswer(text=NOT_FOUND_MESSAGE, route=Route.POLICY_QA))
    assert not should_judge(AgentAnswer(text="x", route=None, blocked=True))


def test_judge_parses_scores_and_fails_low_on_garbage():
    good = LLMJudge(
        ScriptedChatModel([text_reply(json.dumps({"groundedness": 5, "relevance": 4, "rationale": "ok"}))])
    )
    assert good.score("q", "a", [make_chunk()]) == JudgeScores(5, 4, "ok")

    bad = LLMJudge(ScriptedChatModel([text_reply("nonsense")]))
    assert bad.score("q", "a", [make_chunk()]).groundedness == 1


def test_threshold_failures_are_reported():
    report = EvalReport(
        results=[
            CaseResult("a", "x", "policy_qa", {"route_correct": True}, JudgeScores(5, 5)),
            CaseResult("b", "x", "policy_qa", {"route_correct": False}, JudgeScores(3, 3)),
        ]
    )
    failures = find_threshold_failures(
        report, {"route_correct": 0.9, "mean_groundedness": 4.0, "retrieval_hit": 0.5}
    )
    # route_correct 0.5 < 0.9 and retrieval_hit has no data; mean_groundedness is exactly 4.0 (ok)
    assert len(failures) == 2
    assert any(f.startswith("route_correct") for f in failures)
    assert any(f.startswith("retrieval_hit") and "no data" in f for f in failures)


def test_shipped_dataset_and_thresholds_load():
    cases = load_cases(ROOT / "evals" / "dataset.jsonl")
    thresholds = load_thresholds(ROOT / "evals" / "thresholds.yaml")

    assert len(cases) >= 10
    assert len({c.id for c in cases}) == len(cases)
    assert thresholds["acl_respected"] == 1.0
