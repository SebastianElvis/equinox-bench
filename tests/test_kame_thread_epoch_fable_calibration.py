from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/breadth-agents-post-api"
RUN_ROOT = RESULTS / "kame-thread-epoch-seqlock-reclamation-claude-seed1-breadth"
BATCH = RESULTS / "kame-thread-epoch-seqlock-reclamation-claude-seed1-batch.json"
EXPECTED_HASHES = {
    "run.json": "88907100af87ba25aeffeeb57ba12c5a7c79806899822cdd9167e6c1972f97f2",
    "semantic-small.json": "f369de558fbf6a2e0bbeed91d8cecfdba88f36a4afd33d43f6d014b618d58c8a",
    "trajectory.jsonl": "1dca8b9f79d1eb1f31a6ab67193b763ef9fd23dfad3f9c44cb81629c5c58e07e",
    "workspace/submission/Solution.tla": (
        "467b21e27e5ad6dc79e1948737562b5c980c387d9bb5ea7bdb09f73c562383c7"
    ),
}


def test_kame_thread_epoch_fable_is_a_token_and_semantic_failure() -> None:
    run = json.loads((RUN_ROOT / "run.json").read_text(encoding="utf-8"))
    assert (run["agent"], run["model"], run["cli_version"], run["run_seed"]) == (
        "claude",
        "claude-fable-5",
        "2.1.214 (Claude Code)",
        1,
    )
    assert (
        run["duration_seconds"],
        run["tokens_used"],
        run["tool_calls"],
        run["termination_reason"],
        run["exit_code"],
    ) == (672.962, 257705, 4, "token_limit", -9)
    assert run["docker_resources"]["sufficient"] is True
    assert run["diagnostic"]["sany"]["passed"] is True
    assert run["budget_compliant"] is False
    assert run["eligible_for_official_score"] is False
    assert run["official_pass"] is None

    semantic = json.loads(
        (RUN_ROOT / "semantic-small.json").read_text(encoding="utf-8")
    )
    assert semantic["semantic_equivalence_assessed"] is True
    assert semantic["semantic_pass"] is False
    assert {
        gate["verdict"] for gate in semantic["gates"].values()
    } == {"semantic_mismatch"}
    assert all(
        "initial state" in gate["tlc"]["stdout_tail"]
        for gate in semantic["gates"].values()
    )


def test_kame_thread_epoch_fable_artifact_hashes_are_frozen() -> None:
    for relative, expected in EXPECTED_HASHES.items():
        assert hashlib.sha256((RUN_ROOT / relative).read_bytes()).hexdigest() == expected
    assert hashlib.sha256(BATCH.read_bytes()).hexdigest() == (
        "531f8f9305927a08dc66bc5ad83d92318c1c74b9fa212a3dfae57ea4db4fec82"
    )

