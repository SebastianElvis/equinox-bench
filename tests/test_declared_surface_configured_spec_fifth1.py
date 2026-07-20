from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-configured-spec-fifth1-v1.json"


def test_configured_spec_fifth1_freezes_timeout() -> None:
    spec = importlib.util.spec_from_file_location("configured_spec_fifth1", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"timeout": 1},
    }
    assert report["official_pass"] is None
    task = report["tasks"][0]
    assert task["task_id"] == "cartesi-optimistic-batch-recovery"
    assert task["classification"] == "timeout"
    assert all(
        direction["verdict"] == "timeout"
        and direction["duration_seconds"] >= 60
        for direction in task["directions"].values()
    )
    subprocess.run(
        [
            str(ROOT / ".venv/bin/python"),
            str(SCRIPT),
            "--output",
            str(REPORT),
            "--check",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
