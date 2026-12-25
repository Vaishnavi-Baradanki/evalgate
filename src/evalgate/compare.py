import argparse
import json
from pathlib import Path

from evalgate.config import load_thresholds
from evalgate.grader import grade_case


def load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]


def load_outputs(path: Path) -> dict[str, tuple[str, int]]:
    rows = load_jsonl(path)
    return {row["id"]: (row["answer"], int(row["latency_ms"])) for row in rows}


def run_suite(
    cases_path: Path,
    answers: dict[str, tuple[str, int]],
    max_latency_ms: int = 1500,
) -> dict:
    cases = load_jsonl(cases_path)
    results = []
    for case in cases:
        answer, latency = answers.get(case["id"], ("", 9999))
        results.append(
            grade_case(case, answer, latency, max_latency_ms=max_latency_ms)
        )

    passed = sum(1 for r in results if r["passed"])
    pass_rate = passed / len(results) if results else 0.0
    return {
        "total": len(results),
        "passed": passed,
        "pass_rate": round(pass_rate, 4),
        "results": results,
    }


def build_markdown_report(
    baseline: dict | None,
    current: dict,
    max_drop: float,
    blocked: bool,
) -> str:
    status = "BLOCKED (Regression Detected)" if blocked else "PASSED"
    lines = [
        "# EvalGate Regression Report",
        "",
        f"- **Status:** {status}",
        f"- **Candidate Pass Rate:** {current['pass_rate']:.2%} ({current['passed']}/{current['total']})",
    ]
    if baseline is not None:
        drop = baseline["pass_rate"] - current["pass_rate"]
        lines.extend(
            [
                f"- **Baseline Pass Rate:** {baseline['pass_rate']:.2%} ({baseline['passed']}/{baseline['total']})",
                f"- **Pass Rate Drop:** {drop:.2%} (allowed: {max_drop:.2%})",
            ]
        )

    failed = [r for r in current["results"] if not r["passed"]]
    lines.extend(["", "## Failed Cases", ""])
    if not failed:
        lines.append("None — all cases passed.")
    else:
        lines.extend(["| Case ID | Reasons |", "| --- | --- |"])
        for r in failed:
            reasons = ", ".join(r["reasons"]) if r["reasons"] else "failed"
            lines.append(f"| `{r['id']}` | {reasons} |")

    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run EvalGate regression checks on LLM outputs."
    )
    parser.add_argument(
        "--cases",
        type=Path,
        default=Path("data/golden_cases.jsonl"),
        help="Path to golden cases JSONL file.",
    )
    parser.add_argument(
        "--candidate",
        type=Path,
        default=Path("data/baseline_outputs.jsonl"),
        help="Path to candidate model outputs JSONL file.",
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        default=Path("results/baseline.json"),
        help="Path to saved baseline JSON file.",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=None,
        help="Optional path to write a Markdown regression report.",
    )
    parser.add_argument(
        "--save-baseline",
        action="store_true",
        help="Save the candidate run as the new baseline.",
    )
    args = parser.parse_args()

    thresholds = load_thresholds()
    max_drop = thresholds["max_pass_rate_drop"]
    max_latency = thresholds["max_p95_latency_ms"]

    outputs = load_outputs(args.candidate)
    current = run_suite(args.cases, outputs, max_latency_ms=max_latency)

    if args.save_baseline or not args.baseline.exists():
        args.baseline.parent.mkdir(parents=True, exist_ok=True)
        args.baseline.write_text(json.dumps(current, indent=2), encoding="utf-8")
        print(
            f"Saved baseline ({current['passed']}/{current['total']} passed, "
            f"pass_rate={current['pass_rate']:.2%}) -> {args.baseline}"
        )
        if args.report is not None:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            report_md = build_markdown_report(None, current, max_drop, blocked=False)
            args.report.write_text(report_md, encoding="utf-8")
        return

    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    drop = baseline["pass_rate"] - current["pass_rate"]
    blocked = drop > max_drop

    print(f"Baseline pass_rate:  {baseline['pass_rate']:.2%}")
    print(f"Candidate pass_rate: {current['pass_rate']:.2%}")
    print(f"Drop:                {drop:.2%} (allowed: {max_drop:.2%})")

    failed = [r for r in current["results"] if not r["passed"]]
    if failed:
        print("Failed cases:")
        for r in failed:
            print(f"  [FAIL] {r['id']} -> {', '.join(r['reasons'])}")

    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        report_md = build_markdown_report(baseline, current, max_drop, blocked=blocked)
        args.report.write_text(report_md, encoding="utf-8")

    if blocked:
        print("REGRESSION DETECTED: blocking release.")
        raise SystemExit(1)
    print("OK: within allowed threshold.")


if __name__ == "__main__":
    main()