from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORTS = {
    "snapshot": ROOT / "registry/declared-surface-broad-first1-v1.json",
    "spanning": ROOT / "registry/declared-surface-broad-spanning-unbound-v1.json",
    "readers": ROOT / "registry/declared-surface-broad-readers-unbound-v1.json",
}


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_surface_broad_first3", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_reports() -> dict[str, dict]:
    return {
        name: json.loads(path.read_text(encoding="utf-8"))
        for name, path in REPORTS.items()
    }


def assert_broad_diagnostic_contract(report: dict) -> None:
    assert report["diagnostic_only"] is True
    assert report["official_pass"] is None
    assert report["execution"]["all_parser_supported_surfaces"] is True
    assert (
        report["selection"]["surface_selection_policy"]
        == "explicit_all_parser_supported_no_contract_surfaces_v1"
    )
    task = report["tasks"][0]
    assert task["official_pass"] is None
    assert task["semantic_pass"] is None
    assert task["surface_audit_evidence"] == {
        "classification": "empty_top_level_surface",
        "mode": "explicit_all_parser_supported_no_contract_surfaces_v1",
        "parser": {"issues": [], "supported": True},
        "semantic_contract_present": False,
    }


def test_broad_reports_are_exact_and_valid() -> None:
    module = probe_module()
    reports = load_reports()
    for report in reports.values():
        module.validate_report(report)
        assert_broad_diagnostic_contract(report)

    snapshot = reports["snapshot"]
    assert snapshot["summary"] == {
        "tasks": 1,
        "by_classification": {"timeout": 1},
    }
    snapshot_task = snapshot["tasks"][0]
    assert snapshot_task["task_id"] == "snapshot-isolation-key-value-store"
    assert snapshot_task["classification"] == "timeout"
    assert snapshot_task["semantic_equivalence_assessed"] is False
    for direction in snapshot_task["directions"].values():
        assert direction["verdict"] == "timeout"
        assert direction["duration_seconds"] >= 60
        assert direction["diagnostic"]["sany_exit_code"] == 0
        assert direction["diagnostic"]["tlc_exit_code"] is None

    spanning = reports["spanning"]
    assert spanning["summary"] == {
        "tasks": 1,
        "by_classification": {"infrastructure_error": 1},
    }
    spanning_task = spanning["tasks"][0]
    assert spanning_task["task_id"] == "spanning-algorithm-checker"
    assert spanning_task["classification"] == "infrastructure_error"
    assert spanning_task["directions"] == {}
    assert json.loads(spanning_task["error"]) == {
        "valid": False,
        "error": "undeclared root-level finite operator override: NoPrnt, Proc, root",
    }

    readers = reports["readers"]
    assert readers["summary"] == {
        "tasks": 1,
        "by_classification": {"infrastructure_error": 1},
    }
    readers_task = readers["tasks"][0]
    assert readers_task["task_id"] == "readers-writers-lock"
    assert readers_task["classification"] == "infrastructure_error"
    assert readers_task["error"] == "exact identity probe did not pass: None, None"
    for direction in readers_task["directions"].values():
        assert direction["verdict"] is None
        diagnostic = direction["diagnostic"]
        assert diagnostic["sany_exit_code"] == 0
        assert diagnostic["tlc_exit_code"] is None
        assert "Substitution missing for symbol NumActors" in diagnostic["sany_stdout_tail"]


def test_broad_reports_pass_frozen_check() -> None:
    for report in REPORTS.values():
        subprocess.run(
            [
                str(ROOT / ".venv/bin/python"),
                str(SCRIPT),
                "--output",
                str(report),
                "--check",
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
