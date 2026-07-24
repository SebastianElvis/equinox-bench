from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "raft-and-fsync": {
        "source": "upstream/specifications/raft-and-fsync/RaftFsync.tla",
        "source_sha256": (
            "46b9181bac69d0ef83dc1df07449b9473e085033bc4ba6393fc08eb6521773de"
        ),
        "config_sha256": (
            "9bacf923ac153549973445dc4df8cbc3604bc37d14d11021db5cd9b2c3b8d6c4"
        ),
        "prompt_names": ["AdvanceFsyncIndex(i)", "FollowerFsyncBeforeReply"],
    },
    "pull-raft-variant-2": {
        "source": "upstream/specifications/pull-raft/PullRaftVariant2.tla",
        "source_sha256": (
            "9e0e5bfb3fe884645122997ce5fabc722649b8e0085e58707af22aa37b08c884"
        ),
        "config_sha256": (
            "fe0ce0ab7404bd6ff5ec49af96511c37a9832a6ad11b64a46ce1e3bcb1cc2b7c"
        ),
        "prompt_names": [
            "SendPullEntriesRequest(i,j)",
            "LeaderHasAllAckedValues",
        ],
    },
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_raft_variant_pair_preserves_exact_config_and_fails_closed() -> None:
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
        assert report["execution"]["audited_configured_spec_alias_retry"] is True
        assert report["execution"]["audited_exact_config_semantics"] is True
        assert report["execution"]["timeout_seconds_per_direction"] == 60
        assert result["classification"] == "timeout"
        assert result["semantic_equivalence_assessed"] is False
        assert result["semantic_pass"] is None
        assert result["config_sha256"] == expected["config_sha256"]
        assert result["source_sha256"] == expected["source_sha256"]
        assert _sha256(task / expected["source"]) == expected["source_sha256"]
        assert {
            direction["verdict"] for direction in result["directions"].values()
        } == {"timeout"}
        assert all(
            direction["diagnostic"]["sany_exit_code"] == 0
            for direction in result["directions"].values()
        )
        assert status["identity"]["prior_timeout_seconds_per_direction"] == 120
        assert status["status"] == "exact_config_timeout"
        assert status["promoted"] is False
        assert not (task / "analysis/semantic-validation/contract.yaml").exists()
        assert not (task / "analysis/semantic-validation/config.cfg").exists()


def test_raft_variant_pair_prompt_api_comes_from_pinned_source() -> None:
    for task_id, expected in EXPECTED.items():
        task = ROOT / "dataset" / "tasks" / task_id
        prompt = (task / "prompt.md").read_text(encoding="utf-8")
        source = (task / expected["source"]).read_text(encoding="utf-8")

        for signature in expected["prompt_names"]:
            name = signature.split("(", 1)[0]
            assert f"`{signature}" in prompt
            assert name in source
