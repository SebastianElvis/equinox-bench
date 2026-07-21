from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORTS = {
    "spanning-algorithm-checker": ROOT
    / "registry/declared-surface-spanning-exported-constant-retry-v1.json",
    "readers-writers-lock": ROOT
    / "registry/declared-surface-readers-exported-constant-retry-v1.json",
    "practical-smr-multipaxos": ROOT
    / "registry/declared-surface-multipaxos-exported-constant-retry-v1.json",
    "paxos-model-checker": ROOT
    / "registry/declared-surface-paxos-exported-constant-retry-v1.json",
}


def probe_module():
    spec = importlib.util.spec_from_file_location("constant_retry", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_exported_constant_retry_reports_are_exact_and_valid() -> None:
    module = probe_module()
    reports = {
        task_id: json.loads(path.read_text(encoding="utf-8"))
        for task_id, path in REPORTS.items()
    }
    for task_id, report in reports.items():
        module.validate_report(report)
        assert report["selection"]["frozen_task_ids"] == [task_id]
        assert report["execution"]["audited_config_binding_retry"] is True
        assert report["official_pass"] is None
        subprocess.run(
            [str(ROOT / ".venv/bin/python"), str(SCRIPT), "--output", str(REPORTS[task_id]), "--check"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

    spanning = reports["spanning-algorithm-checker"]["tasks"][0]
    readers = reports["readers-writers-lock"]["tasks"][0]
    multipaxos = reports["practical-smr-multipaxos"]["tasks"][0]
    paxos = reports["paxos-model-checker"]["tasks"][0]
    assert spanning["classification"] == "pass"
    assert readers["classification"] == "pass"
    assert multipaxos["classification"] == "timeout"
    assert paxos["classification"] == "infrastructure_error"

    for task, expected in ((spanning, (209, 16, 7)), (readers, (81201, 21527, 13))):
        assert all(
            (
                direction["verdict"],
                direction["states_generated"],
                direction["distinct_states"],
                direction["depth"],
            )
            == ("pass", *expected)
            for direction in task["directions"].values()
        )
    assert all(
        direction["verdict"] == "timeout"
        and direction["duration_seconds"] >= 60
        and direction["diagnostic"]["sany_exit_code"] == 0
        for direction in multipaxos["directions"].values()
    )
    assert "unsafe config scope operator expression for MCAcceptor" in paxos["error"]
