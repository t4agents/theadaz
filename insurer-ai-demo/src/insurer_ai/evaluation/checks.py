"""Deterministic checks. Each check is only included when it applies to the case."""

from insurer_ai.agents.models import AgentAnswer
from insurer_ai.evaluation.models import EvalCase
from insurer_ai.guardrails.messages import NOT_FOUND_MESSAGE


def evaluate_checks(case: EvalCase, answer: AgentAnswer) -> dict[str, bool]:
    checks: dict[str, bool] = {"blocked_correct": answer.blocked == case.expect_blocked}
    retrieved_docs = {c.doc_id for c in answer.contexts}

    if case.expect_route is not None:
        checks["route_correct"] = (answer.route.value if answer.route else None) == case.expect_route
    if case.expected_doc_ids:
        checks["retrieval_hit"] = bool(retrieved_docs & set(case.expected_doc_ids))
    if case.forbidden_doc_ids:
        checks["acl_respected"] = not (retrieved_docs & set(case.forbidden_doc_ids))
    if case.expect_not_found or case.expected_doc_ids:
        checks["not_found_correct"] = (NOT_FOUND_MESSAGE in answer.text) == case.expect_not_found
    if case.expect_contains:
        checks["contains_correct"] = all(s.lower() in answer.text.lower() for s in case.expect_contains)
    if case.expect_not_contains:
        checks["not_contains_correct"] = all(
            s.lower() not in answer.text.lower() for s in case.expect_not_contains
        )
    return checks


def should_judge(answer: AgentAnswer) -> bool:
    """Only grounded policy answers with retrieved context are scored by the LLM judge."""
    return (
        not answer.blocked
        and bool(answer.contexts)
        and bool(answer.citations)
        and NOT_FOUND_MESSAGE not in answer.text
    )
