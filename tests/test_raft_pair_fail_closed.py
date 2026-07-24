from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "standard-raft": {
        "source": "upstream/specifications/standard-raft/Raft.tla",
        "source_sha256": (
            "b83d08207c41fbff029eeee2603b28adc3723bf21cb47c9722ebbdcbe3386dea"
        ),
        "config_sha256": (
            "06c4cfc20adaf5625e833a19887add4819cb3ffc74ebdfbae00b531013fb2470"
        ),
        "timeout": 60,
        "prompt_names": [
            "HandleRequestVoteRequest",
            "RejectAppendEntriesRequest",
            "AcceptAppendEntriesRequest",
            "HandleAppendEntriesResponse",
        ],
    },
    "raft-reconfiguration-joint-consensus": {
        "source": (
            "upstream/specifications/standard-raft/"
            "RaftWithReconfigJointConsensus.tla"
        ),
        "source_sha256": (
            "b5ffa63408944165b65f2b2a84e0f155ffd56e7dd321d5c5c24a1d90a0270add"
        ),
        "config_sha256": (
            "69b318f12ff1406e18d9057870f1bee4046a7da05a2e4ab10dc5ad7d9acdb872"
        ),
        "timeout": 120,
        "prompt_names": [
            "ResetWithSameIdentity",
            "AppendOldNewConfigToLog",
            "AppendNewConfigToLog",
            "HandleSnapshotRequest",
            "HandleSnapshotResponse",
        ],
    },
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_raft_pair_exact_config_probes_timeout_and_fail_closed() -> None:
    for task_id, expected in EXPECTED.items():
        task = ROOT / "dataset" / "tasks" / task_id
        report = json.loads(
            (task / "exact-source-probe.json").read_text(encoding="utf-8")
        )
        result = report["tasks"][0]
        status = yaml.safe_load(
            (task / "semantic-binding-status.yaml").read_text(encoding="utf-8")
        )

        assert report["execution"]["audited_config_binding_retry"] is True
        assert report["execution"]["timeout_seconds_per_direction"] == expected[
            "timeout"
        ]
        assert result["task_id"] == task_id
        assert result["classification"] == "timeout"
        assert result["semantic_equivalence_assessed"] is False
        assert result["semantic_pass"] is None
        assert result["config_sha256"] == expected["config_sha256"]
        assert _sha256(task / expected["source"]) == expected["source_sha256"]
        assert {
            direction["verdict"] for direction in result["directions"].values()
        } == {"timeout"}
        assert all(
            direction["duration_seconds"] >= expected["timeout"]
            and direction["diagnostic"]["sany_exit_code"] == 0
            for direction in result["directions"].values()
        )
        assert status["status"] == "exact_config_timeout"
        assert status["promoted"] is False
        assert status["semantic_contract_present"] is False
        assert not (task / "analysis/semantic-validation/contract.yaml").exists()
        assert not (task / "analysis/semantic-validation/config.cfg").exists()


def test_raft_prompts_name_only_pinned_upstream_actions_and_links() -> None:
    expected_repository = "https://github.com/Vanlightly/raft-tlaplus/blob/"
    for task_id, expected in EXPECTED.items():
        task = ROOT / "dataset" / "tasks" / task_id
        prompt = (task / "prompt.md").read_text(encoding="utf-8")
        source = (task / expected["source"]).read_text(encoding="utf-8")

        assert expected_repository in prompt
        assert "github.com/tlaplus/Examples" not in prompt
        for name in expected["prompt_names"]:
            assert f"`{name}" in prompt
            assert f"{name}" in source
