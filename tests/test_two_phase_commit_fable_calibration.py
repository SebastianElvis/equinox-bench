from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUN_ROOT = (
    ROOT
    / "results"
    / "breadth-agents-post-api"
    / "two-phase-commit-protocol-claude-seed1-breadth"
)
EXPECTED_HASHES = {
    "run.json": "4ae665d34e6c694e599875339f7afdff1bbd441193d214302cbf686ff2e80b1e",
    "semantic-small.json": "0f784ca007b6d8c99a1d12a8d92f2af52baffe67002e13ac5ac2bfffb10fc514",
    "trajectory.jsonl": "57d60bba386c9c45bb8e9f86ca03f69e274f25617c74fef83009d9eab365ad7c",
    "stderr.log": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "workspace/submission/Solution.tla": (
        "85122a6038229cb250a39c7ea578ae90423b239196790446b3c6b85a4ee9ede2"
    ),
    "workspace/submission/Solution.cfg": (
        "f5d0fb8e44e5951cb24100bc7c3f7f990eda9f56897e18b5aca2975d431acf87"
    ),
}


def test_two_phase_commit_fable_is_resource_failure() -> None:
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
    ) == (167.53, 258685, 6, "token_limit", -9)
    assert run["budget_compliant"] is False
    assert run["eligible_for_official_score"] is False
    assert run["official_pass"] is None
    assert run["diagnostic"]["sany"]["passed"] is True
    assert run["diagnostic"]["tlc"]["passed"] is True


def test_two_phase_commit_fable_bounded_semantics_pass() -> None:
    result = json.loads(
        (RUN_ROOT / "semantic-small.json").read_text(encoding="utf-8")
    )
    assert result["semantic_equivalence_assessed"] is True
    assert result["semantic_pass"] is True
    assert result["official_pass"] is None
    for gate in result["gates"].values():
        assert gate["verdict"] == "pass"
        assert gate["tlc"]["states_found"] == 1434
        assert gate["tlc"]["distinct_states"] == 288
        assert "depth of the complete state graph search is 11" in gate["tlc"]["stdout_tail"]


def test_two_phase_commit_fable_raw_hashes_are_frozen() -> None:
    for relative, expected in EXPECTED_HASHES.items():
        assert hashlib.sha256((RUN_ROOT / relative).read_bytes()).hexdigest() == expected
