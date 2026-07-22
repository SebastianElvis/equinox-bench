from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STEM = "minimalstdlib-lockfree-skiplist-reclamation-codex-seed1-v1"
RAW = ROOT / f"registry/frontier-raw-{STEM}.json"
DIAGNOSTIC = ROOT / f"registry/frontier-diagnostic-{STEM}.json"
SEMANTIC = ROOT / f"registry/frontier-semantic-{STEM}.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_generous_skiplist_sol_run_is_hash_linked_and_diagnostic_only() -> None:
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    diagnostic = json.loads(DIAGNOSTIC.read_text(encoding="utf-8"))
    semantic = json.loads(SEMANTIC.read_text(encoding="utf-8"))

    assert raw["model"] == "gpt-5.6-sol"
    assert raw["agent"] == "codex"
    assert raw["run_seed"] == 1
    assert raw["termination_reason"] == "completed"
    assert raw["agent_completed"] is True
    assert raw["budget_compliant"] is True
    assert raw["limits"] == {
        "cpus": 8,
        "memory_gb": 16,
        "token_limit": 20_000_000,
        "tool_call_limit": 300,
        "wall_time_seconds": 5_400,
    }
    assert raw["tokens_used"] == 3_726_960
    assert raw["tool_calls"] == 29
    assert diagnostic["raw_run"] == {
        "path": RAW.relative_to(ROOT).as_posix(),
        "sha256": digest(RAW),
    }
    bounded = diagnostic["bounded_semantic_diagnostic"]
    assert bounded["path"] == SEMANTIC.relative_to(ROOT).as_posix()
    assert bounded["sha256"] == digest(SEMANTIC)
    assert bounded["semantic_pass"] is False
    assert diagnostic["diagnostic_only"] is True
    assert diagnostic["official_pass"] is None

    assert semantic["semantic_equivalence_assessed"] is True
    assert semantic["semantic_pass"] is False
    assert semantic["official_pass"] is None
    assert semantic["comparison_method"] == (
        "finite_observable_trace_language_inclusion"
    )
    assert set(semantic["state_variables"]["candidate"]) - set(
        semantic["state_variables"]["observable"]
    ) == {"cpuMap", "removeTargetGone"}
    for gate in semantic["gates"].values():
        assert gate["verdict"] == "semantic_mismatch"
        assert gate["trace_inclusion"]["complete"] is True
        assert gate["trace_inclusion"]["mismatch_kind"] == "initial_state"
        assert gate["trace_inclusion"]["witness_depth"] == 0


def test_skiplist_sol_report_names_the_pinned_auxiliary_aware_image() -> None:
    report = (
        ROOT
        / "docs/archive/calibration/minimalstdlib-lockfree-skiplist-sol-seed1-20m.md"
    ).read_text(encoding="utf-8")
    assert "3,726,960 measured tokens" in report
    assert "semantic mismatch" in report
    assert "official benchmark" in report
    assert "418dccb20b60710e83b21f637773eb83bfc55a636c292471886f701f704e9f66" in report
