import json
from pathlib import Path


def grade_case(case: dict, answer: str, latency_ms: int) -> dict:
    reasons = []

    for phrase in case.get("must_include", []):
        if phrase.lower() not in answer.lower():
            reasons.append(f"missing '{phrase}'")

    approx_tokens = len(answer.split())
    max_tokens = case.get("max_tokens", 120)
    if approx_tokens > max_tokens:
        reasons.append(f"too long ({approx_tokens} > {max_tokens} words)")

    if latency_ms > 1500:
        reasons.append(f"too slow ({latency_ms}ms)")

    return {
        "id": case["id"],
        "passed": len(reasons) == 0,
        "reasons": reasons,
    }


def main() -> None:
    cases_path = Path("data/golden_cases.jsonl")
    cases = [
        json.loads(line)
        for line in cases_path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]

    # Sample mock answers for your very first test run
    mock_answers = {
        "qa-001": ("Refunds are allowed within 14 days.", 240),
        "qa-002": ("Yes, go to Settings to export CSV.", 310),
        "qa-003": ("Students get 50% off annual plans.", 290),
    }

    results = []
    for case in cases:
        answer, latency = mock_answers.get(case["id"], ("", 9999))
        results.append(grade_case(case, answer, latency))

    passed_count = sum(1 for r in results if r["passed"])
    print(f"Passed {passed_count}/{len(results)} cases")
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        detail = ", ".join(r["reasons"]) if r["reasons"] else "ok"
        print(f"  [{status}] {r['id']} -> {detail}")


if __name__ == "__main__":
    main()