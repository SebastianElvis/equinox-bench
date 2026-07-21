from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-broad-twentyfifth1-v1.json"


def probe_module():
    spec = importlib.util.spec_from_file_location("broad_twentyfifth1", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_kafka_kip_848_freezes_exact_source_config_and_sany_evidence() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    probe_module().validate_report(report)

    assert report["probe_version"] == "declared-surface-broad-twentyfifth1-v1"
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
    assert task["task_id"] == "kafka-consumer-group-kip-848"
    assert task["classification"] == "timeout"
    assert task["semantic_equivalence_assessed"] is False
    assert task["semantic_pass"] is None
    assert task["official_pass"] is None
    assert task["source_path"].endswith(
        "upstream/groupprotocol/consumer_group_protocol_kip_848_v2.tla"
    )
    assert task["source_sha256"] == (
        "d3a25bf417c4ffddddeea9927c36f62f238effd868c4c4820ef9e9ddaae0007a"
    )
    assert task["config_local_path"] == (
        "upstream/groupprotocol/consumer_group_protocol_kip_848_v2.cfg"
    )
    assert task["config_sha256"] == (
        "5839f6ff3cccb65b609edf00c06b001ba8e5474ace1f5214fdfa417945b853e2"
    )
    assert task["scope"]["source_config_sha256"] == task["config_sha256"]
    assert task["config_binding_evidence"]["mode"] == (
        "audited_source_grounded_config_bindings_v1"
    )
    assert task["inherited_constant_bindings"] == {
        "HeartbeatRequestMsg": "HeartbeatRequestMsg",
        "HeartbeatResponseMsg": "HeartbeatResponseMsg",
    }
    assert task["inherited_variable_bindings"] == {
        "messages": "messages",
        "messages_last_discard": "messages_last_discard",
    }
    assert task["header_rename"]["reversible_header_only"] is True

    export = task["init_next_operator_evidence"]
    assert export["passed"] is True
    assert export["result"] == {
        "exit_code": 0,
        "stderr_sha256": (
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        ),
        "stdout_sha256": (
            "9db5946183a0f1b1a4c7fa7277578596f3ef86271da3b578093e234e3e027b41"
        ),
        "timed_out": False,
    }
    assert export["operators"]["init"]["name"] == "Init"
    assert export["operators"]["next"]["name"] == "Next"
    assert export["state_variables"]["names"] == task["variables"]
    assert len(task["variables"]) == 14


def test_kafka_kip_848_timeout_has_real_progress_in_both_directions() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    directions = report["tasks"][0]["directions"]
    expected_progress = {
        "oracle_behavior_in_candidate": (
            "Progress(11)",
            "66,074 states generated",
            "30,093 distinct states found",
        ),
        "candidate_behavior_in_oracle": (
            "Progress(12)",
            "69,886 states generated",
            "31,968 distinct states found",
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


def test_kafka_kip_848_report_passes_frozen_check() -> None:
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
