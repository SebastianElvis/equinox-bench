from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-sany-export-final1-v1.json"


def probe_module():
    spec = importlib.util.spec_from_file_location("sany_export_final1", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_final_sany_export_report_is_exact_and_valid() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)

    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"infrastructure_error": 1},
    }
    assert report["selection"]["operator_export_candidate_rank_limit"] == 64
    task = report["tasks"][0]
    assert task["task_id"] == "lock-history-prophecy-refinement"
    assert task["classification"] == "infrastructure_error"
    assert task["variables"] == ["h_turn", "s", "pc", "lock"]
    for direction in task["directions"].values():
        diagnostic = direction["diagnostic"]
        assert direction["verdict"] == "infrastructure_error"
        assert diagnostic["sany_exit_code"] == 0
        assert diagnostic["tlc_exit_code"] == 255
        assert "current state is not a legal state" in diagnostic["tlc_stdout_tail"]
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
