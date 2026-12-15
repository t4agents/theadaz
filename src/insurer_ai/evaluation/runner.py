from collections.abc import Sequence

from insurer_ai.agents.orchestrator import Orchestrator
from insurer_ai.evaluation.checks import evaluate_checks, should_judge
from insurer_ai.evaluation.judge import LLMJudge
from insurer_ai.evaluation.models import CaseResult, EvalCase, EvalReport
from insurer_ai.identity import UserContext


class EvalRunner:
    def __init__(self, orchestrator: Orchestrator, judge: LLMJudge | None = None) -> None:
        self._orchestrator = orchestrator
        self._judge = judge

    def run(self, cases: Sequence[EvalCase]) -> EvalReport:
        return EvalReport(results=[self._run_case(case) for case in cases])

    def _run_case(self, case: EvalCase) -> CaseResult:
        user = UserContext(user_id=case.user_id, groups=frozenset(case.user_groups))
        answer = self._orchestrator.handle(case.question, user)
        scores = None
        if self._judge is not None and should_judge(answer):
            scores = self._judge.score(case.question, answer.text, answer.contexts)
        return CaseResult(
            case_id=case.id,
            answer=answer.text,
            route=answer.route.value if answer.route else None,
            checks=evaluate_checks(case, answer),
            scores=scores,
        )
