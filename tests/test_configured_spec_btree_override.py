from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-configured-spec-btree-override-v1.json"


def test_btree_override_report_is_exact_and_valid() -> None:
    spec = importlib.util.spec_from_file_location("btree_override", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"pass": 1},
    }
    task = report["tasks"][0]
    assert task["task_id"] == "bounded-btree-operations"
    assert task["nullary_operator_overrides"] == {
        "MISSING": "missing",
        "NIL": "nil",
    }
    for direction in task["directions"].values():
        assert (
            direction["states_generated"],
            direction["distinct_states"],
            direction["depth"],
        ) == (3194818, 374727, 38)
    assert task["official_pass"] is None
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
