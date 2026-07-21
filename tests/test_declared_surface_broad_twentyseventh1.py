from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-broad-twentyseventh1-v1.json"


def probe_module():
    spec = importlib.util.spec_from_file_location("broad_twentyseventh1", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_kafka_kraft_replication_freezes_exact_source_config_and_sany_evidence() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    probe_module().validate_report(report)

    assert report["probe_version"] == "declared-surface-broad-twentyseventh1-v1"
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
    assert task["task_id"] == "kafka-replication-kraft-v3-5"
    assert task["classification"] == "timeout"
    assert task["semantic_equivalence_assessed"] is False
    assert task["semantic_pass"] is None
    assert task["official_pass"] is None
    assert task["source_path"].endswith(
        "upstream/kafka_data_replication/kraft/v3.5/kafka_replication_v3_5.tla"
    )
    assert task["source_sha256"] == (
        "38fb0a0b9927c0c7af9fb337312cc6c558711822e3e12f356a473bcea9f17296"
    )
    assert task["config_local_path"] == (
        "upstream/kafka_data_replication/kraft/v3.5/kafka_replication_v3_5.cfg"
    )
    assert task["config_sha256"] == (
        "c8d13b7f9ba339cd7e5a028ad90c11a9ec02b4ae66ad50be6899bc7c43c5a206"
    )
    assert task["scope"]["source_config_sha256"] == task["config_sha256"]
    assert task["config_binding_evidence"]["mode"] == (
        "audited_source_grounded_config_bindings_v1"
    )
    assignments = task["config_binding_evidence"]["assignments"]
    assert len(assignments) == 60
    assert [
        (assignment["name"], assignment["assigned_value"])
        for assignment in assignments
        if assignment["kind"] == "config_only_model_value"
    ] == [
        ("CONTROLLED_SHUTDOWN", "CONTROLLED_SHUTDOWN"),
        ("HeartbeatRequest", "HeartbeatRequest"),
        ("HeartbeatResponse", "HeartbeatResponse"),
        ("SHUTDOWN_NOW", "SHUTDOWN_NOW"),
    ]
    assert task["inherited_constant_bindings"]["BrokerCount"] == "3"
    assert task["inherited_constant_bindings"]["InitReplicationFactor"] == "3"
    assert task["inherited_constant_bindings"]["MinISR"] == "2"
    assert task["header_rename"]["reversible_header_only"] is True

    export = task["init_next_operator_evidence"]
    assert export["passed"] is True
    assert export["result"] == {
        "exit_code": 0,
        "stderr_sha256": (
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        ),
        "stdout_sha256": (
            "b218d0c4d0f0cd85a3b9483888c11f611f6a2b8d572bb32b63f55c3183ca51d9"
        ),
        "timed_out": False,
    }
    assert export["operators"]["init"]["name"] == "Init"
    assert export["operators"]["next"]["name"] == "Next"
    assert export["state_variables"]["names"] == task["variables"]
    assert len(task["variables"]) == 23
    assert set(task["inherited_variable_bindings"]) == set(task["variables"])


def test_kafka_kraft_replication_timeout_has_real_progress_in_both_directions() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    directions = report["tasks"][0]["directions"]
    expected_progress = {
        "oracle_behavior_in_candidate": (
            "Progress(9)",
            "63,225 states generated",
            "20,502 distinct states found",
        ),
        "candidate_behavior_in_oracle": (
            "Progress(9)",
            "60,069 states generated",
            "19,464 distinct states found",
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


def test_kafka_kraft_replication_report_passes_frozen_check() -> None:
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
