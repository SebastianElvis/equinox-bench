from __future__ import annotations

import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/exported-configured-spec-resolution-audit-v1.json"
SCRIPT = ROOT / "scripts/build_exported_configured_spec_audit.py"


def test_exported_configured_spec_audit_is_reproducible() -> None:
    subprocess.run(
        ["uv", "run", "python", str(SCRIPT), "--check"],
        cwd=ROOT,
        check=True,
    )


def test_audit_resolves_nineteen_and_rejects_eight() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["summary"] == {
        "tasks_audited": 27,
        "by_outcome": {
            "rejected": 8,
            "resolved_transitive_unqualified_export": 19,
        },
    }
    resolved = [
        item
        for item in report["tasks"]
        if item["adapter_outcome"]
        == "resolved_transitive_unqualified_export"
    ]
    assert len(resolved) == 19
    assert any(
        any(
            edge["kind"] == "INSTANCE"
            for edge in item["configured_spec_alias_evidence"][
                "specification_definition"
            ]["export_path"]
        )
        for item in resolved
    )
    for item in resolved:
        evidence = item["configured_spec_alias_evidence"]
        assert evidence["specification_definition"]["source_sha256"]
        assert evidence["operators"]["init"]["source_sha256"]
        assert evidence["operators"]["next"]["source_sha256"]


def test_rejections_remain_explicit_and_source_local() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    rejected = {
        item["task_id"]: item["rejection"]["message"]
        for item in report["tasks"]
        if item["adapter_outcome"] == "rejected"
    }
    assert set(rejected) == {
        "disk-paxos-hdisk-synod",
        "pingcap-resolved-ts",
        "dijkstra-mutex-four-processors",
        "single-lane-bridge-coordination",
        "echo-wave-checker",
        "sailfish-dag-consensus-checker",
        "disruptor-spmc-apalache",
        "disruptor-mpmc-apalache",
    }
    assert all(message for message in rejected.values())
