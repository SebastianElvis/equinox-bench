from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/breadth-agents-post-api"
RUN_ROOT = RESULTS / "azure-cow-btree-crash-consistency-claude-seed1-breadth"
BATCH = RESULTS / "azure-cow-btree-crash-consistency-claude-seed1-batch.json"
EXPECTED_HASHES = {
    "run.json": "2d5ffd1c0c902afd6f06f6361164d921927e2f995fa2fc78ca0332af10843356",
    "semantic-small.json": "a9aafe40baf5372a5bf276315c462d730d1add711c8873ee67d1d193dadffe24",
    "trajectory.jsonl": "12b6a731147d8889134c808b3e0618ab826332fb5738a174735c1253148c6b20",
    "workspace/submission/Solution.tla": (
        "d2cb0f05cf5f8a295d9f1b8c09d11a48c3a7b5dd3914fa575a30fd46f9339bd3"
    ),
}


def test_pre_schema_run_is_resource_valid_but_semantically_excluded() -> None:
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
    ) == (369.771, 286713, 6, "token_limit")
    assert run["docker_resources"]["sufficient"] is True
    assert run["diagnostic"]["sany"]["passed"] is True
    assert run["diagnostic"]["tlc"]["passed"] is True
    assert run["budget_compliant"] is False
    assert run["official_pass"] is None

    semantic = json.loads(
        (RUN_ROOT / "semantic-small.json").read_text(encoding="utf-8")
    )
    assert semantic["semantic_pass"] is False
    assert {
        gate["verdict"] for gate in semantic["gates"].values()
    } == {"semantic_mismatch"}
    tails = [gate["tlc"]["stdout_tail"] for gate in semantic["gates"].values()]
    assert any("addr |->" in tail and "valid |->" in tail for tail in tails)
    assert any("lba |->" in tail and "ok |->" in tail for tail in tails)

    prompt = (
        ROOT / "breadth-tasks/azure-cow-btree-crash-consistency/prompt.md"
    ).read_text(encoding="utf-8")
    assert "[lba |-> l, page |-> p]" in prompt
    assert "entries |-> e, ok |-> b" in prompt


def test_pre_schema_run_hashes_are_frozen() -> None:
    for relative, expected in EXPECTED_HASHES.items():
        assert hashlib.sha256((RUN_ROOT / relative).read_bytes()).hexdigest() == expected
    assert hashlib.sha256(BATCH.read_bytes()).hexdigest() == (
        "03053095668c607e4a1062a4ef06487122e434c2d8616abdc2fbd0da1829d99b"
    )
