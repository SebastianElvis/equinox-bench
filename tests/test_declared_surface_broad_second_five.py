from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORTS = {
    "bridge": ROOT / "registry/declared-surface-broad-bridge-unbound-v1.json",
    "dijkstra": ROOT
    / "registry/declared-surface-broad-empty-constant2-unbound-v1.json",
    "ewd687": ROOT
    / "registry/declared-surface-broad-empty-constant3-unbound-v1.json",
    "echo": ROOT / "registry/declared-surface-broad-echo-unbound-v1.json",
    "sailfish": ROOT / "registry/declared-surface-broad-thirteenth1-v1.json",
}
EXPECTED_TASKS = {
    "bridge": "single-lane-bridge-coordination",
    "dijkstra": "dijkstra-mutual-exclusion",
    "ewd687": "ewd687a-diffusing-termination",
    "echo": "echo-wave-checker",
    "sailfish": "sailfish-dag-consensus-checker",
}
EXPECTED_SURFACE_CLASSIFICATIONS = {
    "bridge": "empty_top_level_surface",
    "dijkstra": "no_declared_surface_mentions",
    "ewd687": "no_declared_surface_mentions",
    "echo": "empty_top_level_surface",
    "sailfish": "partial_declared_surface_mentions",
}


def probe_module():
    spec = importlib.util.spec_from_file_location("broad_second_five", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_reports() -> dict[str, dict]:
    return {
        name: json.loads(path.read_text(encoding="utf-8"))
        for name, path in REPORTS.items()
    }


def assert_missing_substitutions(task: dict, expected: set[str]) -> None:
    assert set(task["directions"]) == {
        "candidate_behavior_in_oracle",
        "oracle_behavior_in_candidate",
    }
    for direction in task["directions"].values():
        assert direction["verdict"] is None
        tail = direction["diagnostic"]["sany_stdout_tail"]
        for symbol in expected:
            assert tail.count(f"Substitution missing for symbol {symbol} ") == 2


def test_reports_freeze_selection_and_exact_adapter_boundaries() -> None:
    module = probe_module()
    reports = load_reports()
    for name, report in reports.items():
        module.validate_report(report)
        assert report["diagnostic_only"] is True
        assert report["official_pass"] is None
        assert report["execution"]["all_parser_supported_surfaces"] is True
        assert report["selection"]["surface_selection_policy"] == (
            "explicit_all_parser_supported_no_contract_surfaces_v1"
        )
        task = report["tasks"][0]
        assert task["task_id"] == EXPECTED_TASKS[name]
        assert task["selection_rank"] == 1
        assert task["official_pass"] is None
        assert task["semantic_pass"] is None
        assert task["surface_audit_evidence"] == {
            "classification": EXPECTED_SURFACE_CLASSIFICATIONS[name],
            "mode": "explicit_all_parser_supported_no_contract_surfaces_v1",
            "parser": {"issues": [], "supported": True},
            "semantic_contract_present": False,
        }
        assert task["init_next_operator_evidence"]["passed"] is True

    for name in ("bridge", "dijkstra", "ewd687", "echo"):
        assert reports[name]["summary"] == {
            "tasks": 1,
            "by_classification": {"infrastructure_error": 1},
        }
        assert reports[name]["tasks"][0]["classification"] == "infrastructure_error"

    assert_missing_substitutions(
        reports["bridge"]["tasks"][0],
        {"CarsRight", "CarsLeft", "Bridge", "Positions"},
    )
    assert json.loads(reports["dijkstra"]["tasks"][0]["error"]) == {
        "valid": False,
        "error": "undeclared root-level finite operator override: defaultInitValue",
    }
    assert_missing_substitutions(
        reports["ewd687"]["tasks"][0], {"Procs", "Leader", "Edges"}
    )
    assert json.loads(reports["echo"]["tasks"][0]["error"]) == {
        "valid": False,
        "error": "undeclared root-level finite operator override: NoNode",
    }


def test_sailfish_freezes_bidirectional_sixty_second_timeout() -> None:
    report = load_reports()["sailfish"]
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"timeout": 1},
    }
    task = report["tasks"][0]
    assert task["classification"] == "timeout"
    assert set(task["directions"]) == {
        "candidate_behavior_in_oracle",
        "oracle_behavior_in_candidate",
    }
    for direction in task["directions"].values():
        assert direction["verdict"] == "timeout"
        assert direction["duration_seconds"] >= 60
        assert direction["diagnostic"]["sany_exit_code"] == 0


def test_reports_pass_frozen_check() -> None:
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
