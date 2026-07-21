from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-broad-tenth1-v1.json"


def test_broad_tenth_report_freezes_chang_roberts_pass() -> None:
    spec = importlib.util.spec_from_file_location("broad_tenth", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"pass": 1},
    }
    assert report["selection"]["surface_selection_policy"] == (
        "explicit_all_parser_supported_no_contract_surfaces_v1"
    )
    assert report["official_pass"] is None
    task = report["tasks"][0]
    assert task["task_id"] == "chang-roberts-apalache-instance"
    assert task["classification"] == "pass"
    for direction in task["directions"].values():
        assert (
            direction["states_generated"],
            direction["distinct_states"],
            direction["depth"],
        ) == (364, 137, 10)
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
