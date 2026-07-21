from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUN_ROOT = (
    ROOT
    / "results/breadth-agents-post-api-current-schema"
    / "azure-cow-btree-crash-consistency-claude-seed1-breadth"
)
EXPECTED_HASHES = {
    "run.json": "c16355b67e3d96b66d6834fd9f49204ce07180f81e871a23ddc9f6f65f2da605",
    "semantic-small.json": "d2bf4fbd31390fa622557092484c63c4b8c9ebec80d4911648981a1c7120d603",
    "trajectory.jsonl": "ea655f1d2a1b1a0a4a7964bd2fc42fa9a43d618742b66e7e26ab7d6c6ca588fc",
    "stderr.log": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "workspace/submission/Solution.tla": (
        "e3db47b3274d48281dbc4145a6d94d104cf47e6e3b338133b75d6521690de847"
    ),
    "workspace/submission/Solution.cfg": (
        "4e690f4c7aeef531231a7862b6ee45eba0e2ad0764c02e4a76ba89c8f10ce354"
    ),
    "workspace/task/prompt.md": (
        "eada7ddd8173924f51ca739438d8795349c9f128f09ca82dcaacae610c218c62"
    ),
}


def test_current_schema_run_freezes_resource_and_build_facts() -> None:
    run = json.loads((RUN_ROOT / "run.json").read_text(encoding="utf-8"))
    assert (run["model"], run["cli_version"], run["run_seed"]) == (
        "claude-fable-5",
        "2.1.214 (Claude Code)",
        1,
    )
    assert (
        run["duration_seconds"],
        run["tokens_used"],
        run["tool_calls"],
        run["termination_reason"],
    ) == (470.967, 288984, 6, "token_limit")
    assert run["limits"]["token_limit"] == 250000
    assert run["budget_compliant"] is False
    assert run["agent_completed"] is False
    assert run["docker_resources"]["sufficient"] is True
    assert run["official_pass"] is None

    diagnostic = run["diagnostic"]
    assert diagnostic["sany"]["passed"] is True
    assert diagnostic["sany"]["exit_code"] == 0
    assert diagnostic["tlc"]["passed"] is True
    assert diagnostic["tlc"]["exit_code"] == 0
    assert (
        diagnostic["tlc"]["states_found"],
        diagnostic["tlc"]["distinct_states"],
    ) == (808216, 61359)
    assert "depth of the complete state graph search is 8" in (
        diagnostic["tlc"]["stdout_tail"]
    )


def test_current_schema_run_freezes_bidirectional_semantic_verdicts() -> None:
    semantic = json.loads(
        (RUN_ROOT / "semantic-small.json").read_text(encoding="utf-8")
    )
    assert semantic["semantic_equivalence_assessed"] is True
    assert semantic["semantic_pass"] is False
    gates = semantic["gates"]

    oracle_in_candidate = gates["oracle_behavior_in_candidate"]
    assert oracle_in_candidate["verdict"] == "pass"
    assert oracle_in_candidate["sany"]["passed"] is True
    assert (
        oracle_in_candidate["tlc"]["states_found"],
        oracle_in_candidate["tlc"]["distinct_states"],
    ) == (56, 20)
    assert "depth of the complete state graph search is 4" in (
        oracle_in_candidate["tlc"]["stdout_tail"]
    )

    candidate_in_oracle = gates["candidate_behavior_in_oracle"]
    assert candidate_in_oracle["verdict"] == "semantic_mismatch"
    assert candidate_in_oracle["sany"]["passed"] is True
    assert (
        candidate_in_oracle["tlc"]["states_found"],
        candidate_in_oracle["tlc"]["distinct_states"],
    ) == (3, 1)
    assert "Invariant SemanticAgreement is violated" in (
        candidate_in_oracle["tlc"]["stdout_tail"]
    )
    assert "depth of the complete state graph search is 1" in (
        candidate_in_oracle["tlc"]["stdout_tail"]
    )


def test_current_schema_raw_hashes_are_frozen() -> None:
    for relative, expected in EXPECTED_HASHES.items():
        assert hashlib.sha256((RUN_ROOT / relative).read_bytes()).hexdigest() == expected

    prompt = (RUN_ROOT / "workspace/task/prompt.md").read_text(encoding="utf-8")
    assert "[lba |-> l, page |-> p]" in prompt
    assert "entries |-> e, ok |-> b" in prompt
