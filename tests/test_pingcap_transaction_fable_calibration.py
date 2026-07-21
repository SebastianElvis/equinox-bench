from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "breadth-agents-post-api"
RUN_ROOT = RESULTS / "pingcap-distributed-transaction-claude-seed1-breadth"
BATCH = RESULTS / "pingcap-distributed-transaction-claude-seed1-batch.json"
EXPECTED_HASHES = {
    "run.json": "d1a22c201afb32efb7d4d368b76608205e9b8f7fbc0276a587e28f19d78676af",
    "trajectory.jsonl": (
        "f659c2cbac407cd57b47c4c24a90e05fcb360c7e711c8b7d96dae2c6d6490528"
    ),
    "stderr.log": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
}


def test_pingcap_fable_is_wall_time_and_package_failure() -> None:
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
    ) == (2700.058, 60813, 2, "wall_time_limit", -9)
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


def test_pingcap_fable_sidecar_failure_is_fail_closed() -> None:
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    assert batch["slot_count"] == 1
    assert batch["completed_count"] == 0
    assert batch["orchestration_error_count"] == 1
    assert batch["official_pass"] is None
    assert batch["semantic_score"] is None
    outcome = batch["outcomes"][0]
    assert outcome["task_id"] == "pingcap-distributed-transaction"
    assert outcome["status"] == "orchestration_error"
    assert "Solution.tla is missing" in outcome["error"]
    assert hashlib.sha256(BATCH.read_bytes()).hexdigest() == (
        "5fd96d0e971d007c0dea847759d716cc4e5e14479ecac9cf7d8d66cd9df20958"
    )


def test_pingcap_fable_hashes_are_frozen() -> None:
    for relative, expected in EXPECTED_HASHES.items():
        assert hashlib.sha256((RUN_ROOT / relative).read_bytes()).hexdigest() == expected
