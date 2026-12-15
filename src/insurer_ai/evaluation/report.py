from insurer_ai.evaluation.models import EvalReport


def find_threshold_failures(report: EvalReport, thresholds: dict[str, float]) -> list[str]:
    metrics = {**report.check_pass_rates(), **report.mean_scores()}
    failures = []
    for name, minimum in thresholds.items():
        value = metrics.get(name)
        if value is None:
            failures.append(f"{name}: no data (threshold {minimum})")
        elif value < minimum:
            failures.append(f"{name}: {value:.2f} < {minimum}")
    return failures


def render_report(report: EvalReport) -> str:
    lines = [f"{'case':<24}{'route':<16}{'pass':<6}failed checks"]
    for r in report.results:
        failed = ", ".join(name for name, ok in r.checks.items() if not ok) or "-"
        lines.append(f"{r.case_id:<24}{(r.route or '-'):<16}{'yes' if r.passed else 'NO':<6}{failed}")
    lines.append("")
    for name, value in sorted({**report.check_pass_rates(), **report.mean_scores()}.items()):
        lines.append(f"{name:<24}{value:.2f}")
    return "\n".join(lines)
