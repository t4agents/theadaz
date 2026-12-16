"""Run the evaluation suite against live Azure resources. Exits 1 if any threshold is missed.

Usage: python scripts/run_eval.py
"""

import json
import sys
from dataclasses import asdict
from pathlib import Path

from insurer_ai.bootstrap import build_judge, build_orchestrator
from insurer_ai.config.loader import get_settings
from insurer_ai.evaluation.dataset import load_cases, load_thresholds
from insurer_ai.evaluation.report import find_threshold_failures, render_report
from insurer_ai.evaluation.runner import EvalRunner

ROOT = Path(__file__).resolve().parent.parent
REPORT_PATH = ROOT / "evals" / "reports" / "latest.json"


def main() -> int:
    settings = get_settings()
    runner = EvalRunner(build_orchestrator(settings), build_judge(settings))
    report = runner.run(load_cases(ROOT / "evals" / "dataset.jsonl"))

    print(render_report(report))
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps([asdict(r) for r in report.results], indent=2, ensure_ascii=False), encoding="utf-8"
    )

    failures = find_threshold_failures(report, load_thresholds(ROOT / "evals" / "thresholds.yaml"))
    if failures:
        print("\nTHRESHOLD FAILURES:\n  " + "\n  ".join(failures))
        return 1
    print("\nAll thresholds met.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
