from pathlib import Path
import yaml


def load_thresholds(path: Path = Path("configs/thresholds.yaml")) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8-sig")) or {}
    return {
        "max_pass_rate_drop": float(data.get("max_pass_rate_drop", 0.03)),
        "max_p95_latency_ms": int(data.get("max_p95_latency_ms", 1500)),
    }