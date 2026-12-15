from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol

from insurer_ai.retrieval.models import RetrievedChunk


@dataclass(frozen=True)
class EvalCase:
    id: str
    question: str
    user_id: str = "demo-user"
    user_groups: tuple[str, ...] = ("public",)
    expect_route: str | None = None
    expected_doc_ids: tuple[str, ...] = ()
    forbidden_doc_ids: tuple[str, ...] = ()
    expect_blocked: bool = False
    expect_not_found: bool = False
    expect_contains: tuple[str, ...] = ()
    expect_not_contains: tuple[str, ...] = ()


@dataclass(frozen=True)
class JudgeScores:
    groundedness: int
    relevance: int
    rationale: str = ""


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    answer: str
    route: str | None
    checks: dict[str, bool]
    scores: JudgeScores | None = None

    @property
    def passed(self) -> bool:
        return all(self.checks.values())


@dataclass(frozen=True)
class EvalReport:
    results: list[CaseResult] = field(default_factory=list)

    def check_pass_rates(self) -> dict[str, float]:
        totals: dict[str, list[bool]] = {}
        for result in self.results:
            for name, ok in result.checks.items():
                totals.setdefault(name, []).append(ok)
        return {name: sum(vals) / len(vals) for name, vals in totals.items()}

    def mean_scores(self) -> dict[str, float]:
        scored = [r.scores for r in self.results if r.scores is not None]
        if not scored:
            return {}
        return {
            "mean_groundedness": sum(s.groundedness for s in scored) / len(scored),
            "mean_relevance": sum(s.relevance for s in scored) / len(scored),
        }


class Judge(Protocol):
    def score(
        self, question: str, answer: str, contexts: Sequence[RetrievedChunk]
    ) -> JudgeScores: ...
