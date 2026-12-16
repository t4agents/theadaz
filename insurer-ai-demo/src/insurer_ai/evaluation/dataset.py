import json
from pathlib import Path

import yaml

from insurer_ai.evaluation.models import EvalCase

_TUPLE_FIELDS = (
    "user_groups",
    "expected_doc_ids",
    "forbidden_doc_ids",
    "expect_contains",
    "expect_not_contains",
)


def load_cases(path: Path) -> list[EvalCase]:
    cases: list[EvalCase] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        for name in _TUPLE_FIELDS:
            if name in raw:
                raw[name] = tuple(raw[name])
        cases.append(EvalCase(**raw))
    return cases


def load_thresholds(path: Path) -> dict[str, float]:
    return {k: float(v) for k, v in yaml.safe_load(path.read_text(encoding="utf-8")).items()}
