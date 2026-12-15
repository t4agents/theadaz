"""Judge backed by the Azure AI Evaluation SDK (GroundednessEvaluator, RelevanceEvaluator).

Drop-in for LLMJudge: same score() signature, same JudgeScores, so thresholds and the CI gate
keep working. The SDK scores 1-5, like our own judge.
"""

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from insurer_ai.evaluation.models import JudgeScores
from insurer_ai.retrieval.models import RetrievedChunk

Evaluator = Callable[..., Mapping[str, Any]]


def _metric(result: Mapping[str, Any], name: str) -> int:
    value = result.get(name, result.get(f"gpt_{name}"))
    try:
        return max(1, min(5, round(float(value))))
    except (TypeError, ValueError):
        return 1  # unparseable evaluator output counts as a failure, like LLMJudge


class AzureAIEvaluationJudge:
    def __init__(self, groundedness: Evaluator, relevance: Evaluator) -> None:
        self._groundedness = groundedness
        self._relevance = relevance

    def score(self, question: str, answer: str, contexts: Sequence[RetrievedChunk]) -> JudgeScores:
        context_text = "\n\n".join(f"[{c.chunk_id}] {c.content}" for c in contexts)
        grounded = self._groundedness(query=question, response=answer, context=context_text)
        relevant = self._relevance(query=question, response=answer)
        return JudgeScores(
            groundedness=_metric(grounded, "groundedness"),
            relevance=_metric(relevant, "relevance"),
            rationale=str(grounded.get("groundedness_reason", "")),
        )
