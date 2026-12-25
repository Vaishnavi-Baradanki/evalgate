from pathlib import Path

from evalgate.compare import build_markdown_report
from evalgate.config import load_thresholds


def test_load_thresholds_reads_yaml(tmp_path: Path) -> None:
    cfg = tmp_path / "thresholds.yaml"
    cfg.write_text(
        "max_pass_rate_drop: 0.05\nmax_p95_latency_ms: 900\n",
        encoding="utf-8",
    )
    thresholds = load_thresholds(cfg)
    assert thresholds["max_pass_rate_drop"] == 0.05
    assert thresholds["max_p95_latency_ms"] == 900


def test_load_thresholds_uses_defaults_when_empty(tmp_path: Path) -> None:
    cfg = tmp_path / "thresholds.yaml"
    cfg.write_text("", encoding="utf-8")
    thresholds = load_thresholds(cfg)
    assert thresholds["max_pass_rate_drop"] == 0.03
    assert thresholds["max_p95_latency_ms"] == 1500


def test_build_markdown_report_lists_failures() -> None:
    baseline = {"total": 2, "passed": 2, "pass_rate": 1.0}
    current = {
        "total": 2,
        "passed": 1,
        "pass_rate": 0.5,
        "results": [
            {"id": "qa-001", "passed": True, "reasons": []},
            {"id": "qa-002", "passed": False, "reasons": ["missing 'CSV'"]},
        ],
    }
    report = build_markdown_report(baseline, current, max_drop=0.03, blocked=True)
    assert "BLOCKED (Regression Detected)" in report
    assert "| `qa-002` | missing 'CSV' |" in report