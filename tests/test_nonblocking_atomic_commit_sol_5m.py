from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
DIAGNOSTIC = (
    ROOT
    / "registry/frontier-diagnostic-nonblocking-atomic-commit-codex-seed1-v2.json"
)
RAW = ROOT / "registry/frontier-raw-nonblocking-atomic-commit-codex-seed1-v2.json"
SEMANTIC = (
    ROOT / "registry/frontier-semantic-nonblocking-atomic-commit-codex-seed1-v2.json"
)
CONTRACT = ROOT / "breadth-tasks/nonblocking-atomic-commit/semantic-contract.yaml"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_sol_five_million_run_is_complete_but_semantically_wrong() -> None:
    result = json.loads(DIAGNOSTIC.read_text(encoding="utf-8"))
    assert result["model"] == "gpt-5.6-sol"
    assert result["limits"] == {
        "cpus": 8,
        "memory_gb": 16,
        "token_limit": 5_000_000,
        "tool_call_limit": 300,
        "wall_time_seconds": 5_400,
    }
    assert result["status"] == "completed"
    assert result["budget_compliant"] is True
    assert result["tokens_used"] == 2_585_482
    assert result["tool_calls"] == 22
    assert result["semantic_equivalence_assessed"] is True
    semantic = result["bounded_semantic_diagnostic"]
    assert semantic["semantic_pass"] is False
    assert set(semantic["directions"].values()) == {"semantic_mismatch"}
    assert semantic["path"] == (
        "registry/frontier-semantic-nonblocking-atomic-commit-codex-seed1-v2.json"
    )
    assert result["official_pass"] is None


def test_sol_five_million_evidence_hashes_are_frozen() -> None:
    assert digest(RAW) == "777e0b781e87a9f6f9d028d789742b01af1ee8d9cd22ce55c85ea90c716a45c6"
    assert digest(DIAGNOSTIC) == (
        "7747be9d225d00b1da4ec1600800faa3bdb4dbd3ec52bda54297ba869fb4f0d7"
    )
    assert digest(SEMANTIC) == (
        "536d8207cc0154012e55e4c6d41571bbd82be812e56e4d56c69091203aa291ed"
    )


def test_candidate_operator_binding_matches_the_prompt_api() -> None:
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    assert contract["candidate_init_operator_path"] == ["InitNB"]
    assert contract["candidate_next_operator_path"] == ["progNNB"]
