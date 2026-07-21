from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUN_ROOT = (
    ROOT
    / "results"
    / "breadth-agents-post-api"
    / "lock-history-prophecy-refinement-claude-seed1-breadth"
)
EXPECTED_HASHES = {
    "run.json": "88e7b03ebfed76e714c6becb2b02b79466935ae7d45675471dc3823c52d00513",
    "trajectory.jsonl": "b7a99b814c4fc7b8679f933af9f8715e328a70f929c385730a3d61e5d055f1a5",
    "stderr.log": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "workspace/submission/Lock.tla": (
        "1530082bf5f11a2e994f02787baddad53ab845f2e9f5a9c39583f24835fc0c23"
    ),
}


def test_lock_history_fable_is_resource_and_package_failure() -> None:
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
    ) == (438.156, 278254, 6, "token_limit", -9)
    assert run["budget_compliant"] is False
    assert run["eligible_for_official_score"] is False
    assert run["official_pass"] is None
    assert run["diagnostic"] is None
    assert run["diagnostic_error"] == (
        "candidate must contain exactly one top-level Solution.tla"
    )
    assert not (RUN_ROOT / "workspace/submission/Solution.tla").exists()


def test_lock_history_fable_hashes_are_frozen() -> None:
    for relative, expected in EXPECTED_HASHES.items():
        assert hashlib.sha256((RUN_ROOT / relative).read_bytes()).hexdigest() == expected
