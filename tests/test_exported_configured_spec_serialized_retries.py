from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "registry/exported-configured-spec-resolution-audit-v1.json"
AUDIT_SCRIPT = ROOT / "scripts/build_exported_configured_spec_audit.py"
REPORTS = {
    "snapshot-isolation-key-value-store": ROOT
    / "registry/exported-configured-spec-snapshot-serialized-v1.json",
    "lamport-fast-mutual-exclusion": ROOT
    / "registry/exported-configured-spec-lamport-serialized-v1.json",
}
EXPECTED_VARIABLES = {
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


def test_canonical_exported_spec_audit_is_current() -> None:
    subprocess.run(
        ["uv", "run", "python", str(AUDIT_SCRIPT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["summary"]["tasks_audited"] == 27


def test_serialized_retries_are_pinned_authoritative_timeouts() -> None:
    frozen_input_hashes = set()
    for task_id, path in REPORTS.items():
        report = json.loads(path.read_text(encoding="utf-8"))
        attestation = json.loads(path.with_suffix(".attestation.json").read_text())
        task = report["tasks"][0]

        assert attestation["report_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
        assert attestation["authoritative_runtime_verdict"] is True
        assert attestation["promotion_eligible"] is False
        assert attestation["queue_mode"] == (
            "serialized_no_overlapping_semantic_container"
        )
        assert report["summary"] == {
            "by_classification": {"timeout": 1},
            "tasks": 1,
        }
        assert task["task_id"] == task_id
        assert task["classification"] == "timeout"
        assert task["variables"] == EXPECTED_VARIABLES[task_id]
        assert report["selection"]["frozen_input_sha256"] == attestation[
            "frozen_input_sha256"
        ]
        frozen_input_hashes.add(attestation["frozen_input_sha256"])

        for direction_name, direction in task["directions"].items():
            assert attestation["directions"][direction_name] == "timeout"
            assert direction["verdict"] == "timeout"
            assert direction["duration_seconds"] >= 60
            assert direction["diagnostic"]["sany_exit_code"] == 0
            assert "Computing initial states" in direction["diagnostic"][
                "tlc_stdout_tail"
            ]

    assert frozen_input_hashes == {
        "41861bbd9968864e72e3060532df7346484d7dd9e46304281d925151ca26e08d"
    }
