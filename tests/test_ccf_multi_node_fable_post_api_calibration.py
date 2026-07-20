from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUN_ROOT = (
    ROOT
    / "results"
    / "breadth-agents-post-api"
    / "ccf-multi-node-consistency-claude-seed1-breadth"
)
EXPECTED_HASHES = {
    "run.json": "f2d0838b73203f226abae06a08f0016de9dd45050d5d0bd8c4fc0c0e57ee4842",
    "semantic-small.json": "a2db0b995d02938dba1070c0dc4fd6426eb334358b315f62faa56b7f31ea6db6",
    "trajectory.jsonl": "fc9570809b3d3b0bc946d6a9072ac725d6bc45d5c94581edaf8a27c83411f240",
    "stderr.log": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "workspace/submission/Solution.tla": (
        "0a48eae96d5bd6212c0c698645ac16685bfdb6aeb96b363856a025e7640cb22d"
    ),
}


def test_ccf_post_api_fable_run_is_exact_resource_failure() -> None:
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
    ) == (806.024, 292555, 6, "token_limit", -9)
    assert run["budget_compliant"] is False
    assert run["eligible_for_official_score"] is False
    assert run["official_pass"] is None
    assert run["diagnostic"]["sany"]["passed"] is True


def test_ccf_post_api_fable_run_has_bidirectional_semantic_mismatches() -> None:
    result = json.loads(
        (RUN_ROOT / "semantic-small.json").read_text(encoding="utf-8")
    )
    assert result["semantic_equivalence_assessed"] is True
    assert result["semantic_pass"] is False
    assert result["official_pass"] is None
    expected = {
        "candidate_behavior_in_oracle": (3, 3, "depth of the complete state graph search is 2"),
        "oracle_behavior_in_candidate": (61, 37, "depth of the complete state graph search is 5"),
    }
    for name, (states, distinct, depth_text) in expected.items():
        gate = result["gates"][name]
        assert gate["verdict"] == "semantic_mismatch"
        assert gate["tlc"]["states_found"] == states
        assert gate["tlc"]["distinct_states"] == distinct
        assert depth_text in gate["tlc"]["stdout_tail"]


def test_ccf_post_api_fable_raw_artifact_hashes_are_frozen() -> None:
    for relative, expected in EXPECTED_HASHES.items():
        assert hashlib.sha256((RUN_ROOT / relative).read_bytes()).hexdigest() == expected
