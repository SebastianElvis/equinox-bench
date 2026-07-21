from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORTS = {
    "snapshot-isolation-key-value-store": ROOT
    / "registry/declared-surface-upstream-small-snapshot-timeout120-v1.json",
    "practical-smr-multipaxos": ROOT
    / "registry/declared-surface-upstream-small-multipaxos-timeout120-v1.json",
}


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_audited_120_second_smaller_config_results_are_frozen() -> None:
    module = probe_module()
    tasks = {}
    for task_id, path in REPORTS.items():
        report = json.loads(path.read_text(encoding="utf-8"))
        module.validate_report(report)
        subprocess.run(
            [str(ROOT / ".venv/bin/python"), str(SCRIPT), "--output", str(path), "--check"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        assert report["execution"]["audited_timeout_retry"] is True
        assert report["execution"]["timeout_seconds_per_direction"] == 120
        assert report["official_pass"] is None
        tasks[task_id] = report["tasks"][0]

    snapshot = tasks["snapshot-isolation-key-value-store"]
    assert snapshot["classification"] == "timeout"
    assert snapshot["semantic_pass"] is None
    assert all(
        direction["verdict"] == "timeout"
        and direction["duration_seconds"] >= 120
        and direction["diagnostic"]["sany_exit_code"] == 0
        for direction in snapshot["directions"].values()
    )

    multipaxos = tasks["practical-smr-multipaxos"]
    assert multipaxos["classification"] == "pass"
    assert multipaxos["semantic_pass"] is True
    assert all(
        (
            direction["verdict"],
            direction["states_generated"],
            direction["distinct_states"],
            direction["depth"],
        )
        == ("pass", 6478046, 2062561, 28)
        and 95 <= direction["duration_seconds"] < 100
        for direction in multipaxos["directions"].values()
    )
