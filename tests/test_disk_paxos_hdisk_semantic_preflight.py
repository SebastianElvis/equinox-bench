from __future__ import annotations

import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-disk-paxos-hdisk-v1.json"
TASK = ROOT / "breadth-tasks/disk-paxos-hdisk-synod"


def test_disk_paxos_preflight_is_exact_and_fail_closed() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["probe_version"] == "declared-surface-disk-paxos-hdisk-v1"
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"timeout": 1},
    }
    assert report["selection"]["explicit_task_ids"] == [
        "disk-paxos-hdisk-synod"
    ]
    assert report["execution"]["sany_operator_export_preflight"] is True
    assert report["execution"]["audited_config_binding_retry"] is True

    task = report["tasks"][0]
    assert task["classification"] == "timeout"
    assert task["semantic_equivalence_assessed"] is False
    assert task["semantic_pass"] is None
    assert task["config_sha256"] == (
        "76994aae4c323b971b05cc6604f92213f7bf6f147cf40074c1b03fecf5d1005c"
    )
    assert task["oracle_init_operator_path"] == ["HInit"]
    assert task["oracle_next_operator_path"] == ["HNext"]
    assert task["config_scope_extends"] == ["FiniteSets"]
    assert task["exported_constant_substitutions"] == {
        "Ballot": "BallotImpl",
        "IsMajority": "IsMajorityImpl",
    }
    assert task["variables"] == [
        "allInput",
        "chosen",
        "disk",
        "dblock",
        "phase",
        "disksWritten",
        "blocksRead",
        "input",
        "output",
    ]
    for direction in task["directions"].values():
        assert direction["verdict"] == "timeout"
        assert direction["duration_seconds"] >= 60
        assert direction["diagnostic"]["sany_exit_code"] == 0
        assert "Finished computing initial states: 8 distinct states" in (
            direction["diagnostic"]["tlc_stdout_tail"]
        )

    assert not (TASK / "semantic-contract.yaml").exists()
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
