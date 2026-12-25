# EvalGate

![EvalGate CI](https://github.com/Vaishnavi-Baradanki/evalgate/actions/workflows/eval.yml/badge.svg)

EvalGate is an automated LLM evaluation and regression-gating harness written in Python. It grades model outputs against a multi-category golden dataset using configurable YAML thresholds, detects regressions against a saved baseline, generates Markdown reports, and runs automatically in GitHub Actions CI.

## Features
- **Multi-category golden dataset (`data/golden_cases.jsonl`)**: 12 evaluation cases across Q&A, summarization, safety/refusal, and JSON formatting.
- **Dynamic thresholds (`configs/thresholds.yaml`)**: Configure allowed pass-rate drop and max latency without editing code.
- **CLI regression gate (`src/evalgate/compare.py`)**: Compare any candidate JSONL output file against `results/baseline.json` and exit non-zero on regression.
- **Markdown reporting**: Generate structured failure tables with `--report` and surface them in GitHub Actions job summaries.
- **Automated CI (`.github/workflows/eval.yml`)**: Runs `pytest`, grader validation, and regression checks on every push and pull request.

## Project Structure
```text
evalgate/
  .github/workflows/eval.yml
  configs/thresholds.yaml
  data/
    golden_cases.jsonl
    baseline_outputs.jsonl
    candidate_outputs.jsonl
  results/baseline.json
  src/evalgate/
    config.py
    grader.py
    compare.py
  tests/test_grader.py
  README.md