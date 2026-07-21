from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUN_ROOT = (
    ROOT
    / "results"
    / "breadth-agents-post-api"
    / "readers-writers-lock-claude-seed1-breadth"
)
EXPECTED_HASHES = {
    "run.json": "3a766f87446b33e3c9dca9a0ba749459e4466bbed575d8ec5315560f8b534f7b",
    "semantic-small.json": (
        "6832defd63c832cd2bd219ac6a7ec9798fa5622af32d36bb6fa04773c2ac5f91"
    ),
    "trajectory.jsonl": (
        "3ed25abf230f113c2be81b9d6448af574548019770f38a0b0876499a3c962149"
    ),
    "stderr.log": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "workspace/submission/Solution.tla": (
        "015277e2e8f6627614c882a6218d7dfc0ca27b2d08d1b99390e0de8fb0bd7807"
    ),
    "workspace/submission/Solution.cfg": (
        "4d8d1af8115134d2e782402c3057e983092b3a6b72ed157a249fca7f90b6deb3"
    ),
}


def test_readers_writers_fable_is_resource_failure_and_semantic_pass() -> None:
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
    ) == (159.14, 272554, 8, "token_limit", -9)
    assert run["budget_compliant"] is False
    assert run["eligible_for_official_score"] is False
    assert run["official_pass"] is None
    assert run["semantic_score"] is None
    assert run["diagnostic"]["sany"]["passed"] is True
    assert run["diagnostic"]["tlc"]["passed"] is True

    semantic = json.loads(
        (RUN_ROOT / "semantic-small.json").read_text(encoding="utf-8")
    )
    assert semantic["semantic_equivalence_assessed"] is True
    assert semantic["semantic_pass"] is True
    assert semantic["official_pass"] is None
    for gate in (
        "candidate_behavior_in_oracle",
        "oracle_behavior_in_candidate",
    ):
        result = semantic["gates"][gate]
        assert result["verdict"] == "pass"
        assert result["tlc"]["states_found"] == 81201
        assert result["tlc"]["distinct_states"] == 21527


def test_readers_writers_fable_hashes_are_frozen() -> None:
    for relative, expected in EXPECTED_HASHES.items():
        assert hashlib.sha256((RUN_ROOT / relative).read_bytes()).hexdigest() == expected
