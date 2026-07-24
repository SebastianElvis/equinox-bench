from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "poison-apple-blocking-queue": {
        "source": "upstream/BlockingQueuePoisonApple.tla",
        "source_sha256": (
            "1695bd49adcc3414ed7f1c5feb23eed29c36d8cca1ee106fb75d7d59c7ccea09"
        ),
        "config_sha256": (
            "af6cf7f7a62e43194fa83ec60056a72a44ee112d121abdbdeb34aa0e0450d22f"
        ),
        "timeout": 120,
        "prompt_names": ["Put(t, d)", "Get(t)", "GlobalTermination"],
    },
    "pingcap-raft-merge": {
        "source": "upstream/RaftMerge/RaftMerge.tla",
        "source_sha256": (
            "f9627721c8ab91b57d28e6b2454aa4cbdba91d79704e234298dc877289b3553b"
        ),
        "config_sha256": (
            "cc2bbe051efb681fe46c30398dd995bb85e74473e7b460292257a9af47cca794"
        ),
        "timeout": 60,
        "prompt_names": [
            "HandleAppendEntriesRequest(i, j, r, m)",
            "ApplyMergeLogStep2(i)",
            "RaftMergeInvariant",
        ],
    },
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_scheduler_pair_exact_config_probes_timeout_and_fail_closed() -> None:
    for task_id, expected in EXPECTED.items():
        task = ROOT / "dataset" / "tasks" / task_id
        report = json.loads(
            (task / "exact-source-probe.json").read_text(encoding="utf-8")
        )
        result = report["tasks"][0]
        status = yaml.safe_load(
            (task / "semantic-binding-status.yaml").read_text(encoding="utf-8")
        )

        assert report["execution"]["audited_exact_config_semantics"] is True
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


def test_scheduler_pair_prompt_api_comes_from_pinned_source() -> None:
    for task_id, expected in EXPECTED.items():
        task = ROOT / "dataset" / "tasks" / task_id
        prompt = (task / "prompt.md").read_text(encoding="utf-8")
        source = (task / expected["source"]).read_text(encoding="utf-8")

        for signature in expected["prompt_names"]:
            name = signature.split("(", 1)[0]
            assert f"`{signature}" in prompt
            assert name in source
