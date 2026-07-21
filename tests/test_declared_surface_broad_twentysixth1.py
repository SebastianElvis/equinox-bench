from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-broad-twentysixth1-v1.json"


def probe_module():
    spec = importlib.util.spec_from_file_location("broad_twentysixth1", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_raft_joint_consensus_freezes_exact_source_config_and_sany_evidence() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    probe_module().validate_report(report)

    assert report["probe_version"] == "declared-surface-broad-twentysixth1-v1"
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"timeout": 1},
    }
    assert report["diagnostic_only"] is True
    assert report["official_pass"] is None
    assert report["execution"]["sany_operator_export_preflight"] is True
    assert report["execution"]["audited_config_binding_retry"] is True
    assert report["execution"]["timeout_seconds_per_direction"] == 60

    task = report["tasks"][0]
    assert task["task_id"] == "raft-reconfiguration-joint-consensus"
    assert task["classification"] == "timeout"
    assert task["semantic_equivalence_assessed"] is False
    assert task["semantic_pass"] is None
    assert task["official_pass"] is None
    assert task["source_path"].endswith(
        "upstream/specifications/standard-raft/RaftWithReconfigJointConsensus.tla"
    )
    assert task["source_sha256"] == (
        "b5ffa63408944165b65f2b2a84e0f155ffd56e7dd321d5c5c24a1d90a0270add"
    )
    assert task["config_local_path"] == (
        "upstream/specifications/standard-raft/RaftWithReconfigJointConsensus.cfg"
    )
    assert task["config_sha256"] == (
        "69b318f12ff1406e18d9057870f1bee4046a7da05a2e4ab10dc5ad7d9acdb872"
    )
    assert task["scope"]["source_config_sha256"] == task["config_sha256"]
    assert task["config_binding_evidence"]["mode"] == (
        "audited_source_grounded_config_bindings_v1"
    )
    assert [
        (assignment["name"], assignment["assigned_value"])
        for assignment in task["config_binding_evidence"]["assignments"]
    ] == [("n1", "n1"), ("n2", "n2"), ("n3", "n3"), ("n4", "n4"), ("v1", "v1")]
    assert task["header_rename"]["reversible_header_only"] is True

    export = task["init_next_operator_evidence"]
    assert export["passed"] is True
    assert export["result"] == {
        "exit_code": 0,
        "stderr_sha256": (
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        ),
        "stdout_sha256": (
            "5a3344edcca4abf746121bb3b35b6ad02f00d3fceb549f5126ac17dfd20c453b"
        ),
        "timed_out": False,
    }
    assert export["operators"]["init"]["name"] == "Init"
    assert export["operators"]["next"]["name"] == "Next"
    assert export["state_variables"]["names"] == task["variables"]
    assert len(task["variables"]) == 16


def test_raft_joint_consensus_timeout_has_real_progress_in_both_directions() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    directions = report["tasks"][0]["directions"]
    expected_progress = {
        "oracle_behavior_in_candidate": (
            "Progress(9)",
            "70,197 states generated",
            "26,374 distinct states found",
        ),
        "candidate_behavior_in_oracle": (
            "Progress(9)",
            "70,584 states generated",
            "26,516 distinct states found",
        ),
    }

    for name, fragments in expected_progress.items():
        direction = directions[name]
        assert direction["verdict"] == "timeout"
        assert direction["duration_seconds"] >= 60
        assert direction["states_generated"] is None
        assert direction["distinct_states"] is None
        diagnostic = direction["diagnostic"]
        assert diagnostic["sany_exit_code"] == 0
        assert diagnostic["sany_stderr_tail"] == ""
        assert diagnostic["tlc_exit_code"] is None
        assert "Finished computing initial states: 1 distinct state" in (
            diagnostic["tlc_stdout_tail"]
        )
        for fragment in fragments:
            assert fragment in diagnostic["tlc_stdout_tail"]


def test_raft_joint_consensus_report_passes_frozen_check() -> None:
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
