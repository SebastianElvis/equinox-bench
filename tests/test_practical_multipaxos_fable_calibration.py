from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "breadth-agents-post-api"
RUN_ROOT = RESULTS / "practical-smr-multipaxos-claude-seed1-breadth"
BATCH = RESULTS / "practical-smr-multipaxos-claude-seed1-batch.json"
EXPECTED_HASHES = {
    "run.json": "8f7f404d7e088133387bb2ed7c9405b5cf5e3c7902a23aa3e68fec8df52c70b9",
    "trajectory.jsonl": (
        "0a53eeffe3a94208182654562274e401022d447260fc754dd4a5f7e64e908ea1"
    ),
    "stderr.log": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
}


def test_multipaxos_fable_is_resource_and_package_failure() -> None:
    run = json.loads((RUN_ROOT / "run.json").read_text(encoding="utf-8"))
    assert (
        run["agent"],
        run["model"],
        run["cli_version"],
        run["run_seed"],
    ) == ("claude", "claude-fable-5", "2.1.214 (Claude Code)", 1)
    assert (
        run["duration_seconds"],
        run["tokens_used"],
        run["tool_calls"],
        run["termination_reason"],
        run["exit_code"],
    ) == (1515.753, 281281, 4, "token_limit", -9)
    assert run["budget_compliant"] is False
    assert run["eligible_for_official_score"] is False
    assert run["official_pass"] is None
    assert run["semantic_score"] is None
    assert run["diagnostic"] is None
    assert run["diagnostic_error"] == (
        "candidate must contain exactly one top-level Solution.tla"
    )
    assert not (RUN_ROOT / "workspace/submission/Solution.tla").exists()
    assert not (RUN_ROOT / "semantic-small.json").exists()


def test_multipaxos_fable_sidecar_failure_is_fail_closed() -> None:
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    assert batch["slot_count"] == 1
    assert batch["completed_count"] == 0
    assert batch["orchestration_error_count"] == 1
    assert batch["official_pass"] is None
    assert batch["semantic_score"] is None
    outcome = batch["outcomes"][0]
    assert outcome["task_id"] == "practical-smr-multipaxos"
    assert outcome["status"] == "orchestration_error"
    assert "Solution.tla is missing" in outcome["error"]
    assert hashlib.sha256(BATCH.read_bytes()).hexdigest() == (
        "4c7eb439b781b48a02fda085c64c7d00432fb0cca7c4d19cada1ccadc44553db"
    )


def test_multipaxos_fable_hashes_are_frozen() -> None:
    for relative, expected in EXPECTED_HASHES.items():
        assert hashlib.sha256((RUN_ROOT / relative).read_bytes()).hexdigest() == expected
