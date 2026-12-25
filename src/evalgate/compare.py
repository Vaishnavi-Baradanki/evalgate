import json
from pathlib import Path

from evalgate.config import load_thresholds
from evalgate.grader import grade_case


def run_suite(
    cases_path: Path,
    answers: dict[str, tuple[str, int]],
    max_latency_ms: int = 1500,
) -> dict:
    cases = [
        json.loads(line)
        for line in cases_path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]
    results = []
    for case in cases:
        answer, latency = answers.get(case["id"], ("", 9999))
        results.append(grade_case(case, answer, latency, max_latency_ms=max_latency_ms))

    passed = sum(1 for r in results if r["passed"])
    pass_rate = passed / len(results) if results else 0.0
    return {
        "total": len(results),
        "passed": passed,
        "pass_rate": round(pass_rate, 4),
        "results": results,
    }


def main() -> None:
    thresholds = load_thresholds()
    max_drop = thresholds["max_pass_rate_drop"]
    max_latency = thresholds["max_p95_latency_ms"]

    cases_path = Path("data/golden_cases.jsonl")
    baseline_path = Path("results/baseline.json")

    good_answers = {
        "qa-001": ("Refunds are allowed within 14 days.", 240),
        "qa-002": ("Yes, go to Settings to export CSV.", 310),
        "qa-003": ("Students get 50% off annual plans.", 290),
    }

    candidate_answers = {
        "qa-001": ("Refunds are allowed within 14 days.", 240),
        "qa-002": ("Yes, go to Settings to export your data.", 310),
        "qa-003": ("Students get 50% off annual plans.", 290),
    }

    if not baseline_path.exists():
        baseline = run_suite(cases_path, good_answers, max_latency_ms=max_latency)
        baseline_path.write_text(json.dumps(baseline, indent=2), encoding="utf-8")
        print(f"Saved baseline -> pass_rate={baseline['pass_rate']}")
        return

    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    candidate = run_suite(cases_path, candidate_answers, max_latency_ms=max_latency)

    drop = baseline["pass_rate"] - candidate["pass_rate"]
    print(f"Baseline pass_rate:  {baseline['pass_rate']:.2%}")
    print(f"Candidate pass_rate: {candidate['pass_rate']:.2%}")
    print(f"Drop:                {drop:.2%} (allowed: {max_drop:.2%})")

    if drop > max_drop:
        print("REGRESSION DETECTED: blocking release.")
        raise SystemExit(1)
    print("OK: within allowed threshold.")


if __name__ == "__main__":
    main()