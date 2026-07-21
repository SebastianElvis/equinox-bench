from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORTS = {
    "snapshot-isolation-key-value-store": ROOT
    / "registry/declared-surface-upstream-small-snapshot-v1.json",
    "practical-smr-multipaxos": ROOT
    / "registry/declared-surface-upstream-small-multipaxos-v1.json",
}
EXPECTED = {
    "snapshot-isolation-key-value-store": (
        "specifications/KeyValueStore/MCKVSSafetySmall.cfg",
        "2360ddff6cac82d84a7077e35cd5e77e7acf81a5d37fc37bc10f335082854103",
        "450,281 states generated",
    ),
    "practical-smr-multipaxos": (
        "specifications/MultiPaxos-SMR/MultiPaxos_MC_small.cfg",
        "0cc59be82d3e1e06f850ca272582b6982a06f75fe6f8d14ad36d1c207d50e24b",
        "144,016 states generated",
    ),
}


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_exact_upstream_smaller_profiles_are_frozen_timeouts() -> None:
    module = probe_module()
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
        assert report["summary"] == {
            "tasks": 1,
            "by_classification": {"timeout": 1},
        }
        task = report["tasks"][0]
        config, digest, progress = EXPECTED[task_id]
        assert task["task_id"] == task_id
        assert task["classification"] == "timeout"
        assert task["config_upstream_path"] == config
        assert task["config_sha256"] == digest
        assert task["official_pass"] is None
        assert task["semantic_pass"] is None
        assert all(
            direction["verdict"] == "timeout"
            and direction["duration_seconds"] >= 60
            and direction["diagnostic"]["sany_exit_code"] == 0
            for direction in task["directions"].values()
        )
        assert any(
            progress in direction["diagnostic"]["tlc_stdout_tail"]
            for direction in task["directions"].values()
        )
