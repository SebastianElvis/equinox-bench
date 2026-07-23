from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/exported-configured-spec-state-binding2-v1.json"
ATTESTATION = REPORT.with_suffix(".attestation.json")
def test_state_binding_retry_is_valid_but_non_authoritative() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    attestation = json.loads(ATTESTATION.read_text(encoding="utf-8"))

    assert attestation["report_sha256"] == hashlib.sha256(REPORT.read_bytes()).hexdigest()
    assert attestation["authoritative"] is False
    assert attestation["classification_use"] == (
        "diagnostic_only_do_not_promote_or_classify"
    )
    assert attestation["reason"] == "concurrent_eight_cpu_semantic_probe_contention"
    assert report["selection"]["frozen_input_sha256"] == (
        hashlib.sha256(
            (
                ROOT
                / "registry/exported-configured-spec-resolution-audit-v1.json"
            ).read_bytes()
        ).hexdigest()
    )
    assert report["summary"] == {
        "by_classification": {"timeout": 2},
        "tasks": 2,
    }

    expected_variables = {
        "snapshot-isolation-key-value-store": [
            "store",
            "tx",
            "snapshotStore",
            "written",
            "missed",
        ],
        "lamport-fast-mutual-exclusion": [
            "clock",
            "req",
            "ack",
            "network",
            "crit",
        ],
    }
    assert [task["task_id"] for task in report["tasks"]] == attestation["task_ids"]
    for task in report["tasks"]:
        assert task["classification"] == "timeout"
        assert task["variables"] == expected_variables[task["task_id"]]
        assert set(task["directions"]) == {
            "candidate_behavior_in_oracle",
            "oracle_behavior_in_candidate",
        }
        for direction in task["directions"].values():
            assert direction["verdict"] == "timeout"
            assert direction["duration_seconds"] >= 60
            assert direction["diagnostic"]["sany_exit_code"] == 0
            assert "Computing initial states" in direction["diagnostic"][
                "tlc_stdout_tail"
            ]
