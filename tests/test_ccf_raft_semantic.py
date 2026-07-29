from __future__ import annotations

from pathlib import Path

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.tla.semantics import (
    ObservableSemanticContract,
    extract_constant_config,
)
from tla_agent_bench.io import load_model


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/ccf-raft-model-checking"
UPSTREAM = PACKAGE / "upstream/tla/consensus/MCccfraft.tla"


def test_ccf_semantic_contract_covers_the_complete_checker_state() -> None:
    task, result = validate_intake_task(PACKAGE / "task.yaml")
    contract = load_model(
        PACKAGE / "analysis/semantic-validation/contract.yaml", ObservableSemanticContract
    )

    assert task.task_id == "ccf-raft-model-checking"
    assert result["prompt_verified"] is True
    assert contract.upstream_module == "MCccfraft"
    assert contract.init_operator == "Init"
    assert contract.next_operator == "Next"
    assert contract.shared_scope_module == "CCFRaftSemanticScope"
    assert contract.shared_scope_state_constraint == "StateConstraint"
    assert contract.variables == [
        "preVoteStatus",
        "messages",
        "configurations",
        "hasJoined",
        "retirementCompleted",
        "currentTerm",
        "leadershipState",
        "membershipState",
        "votedFor",
        "isNewFollower",
        "log",
        "commitIndex",
        "votesGranted",
        "sentIndex",
        "matchIndex",
    ]


def test_ccf_semantic_scope_is_one_node_and_preserves_upstream_modules() -> None:
    finite_config = (PACKAGE / "analysis/semantic-validation/config.cfg").read_text(encoding="utf-8")
    constants = extract_constant_config(finite_config)
    scope = (PACKAGE / "CCFRaftSemanticScope.tla").read_text(encoding="utf-8")

    assert "Servers = {n1}" in constants
    assert "currentTerm[i] <= 2" in scope
    assert "Len(log[i]) <= 3" in scope
    assert "Len(messages[i]) <= 1" in scope
    assert "SPECIFICATION" not in constants
    assert "INVARIANT" not in constants


def test_ccf_gold_wrapper_is_a_module_header_rename_only() -> None:
    upstream = UPSTREAM.read_text(encoding="utf-8")
    old_header = "---------- MODULE MCccfraft ----------"
    new_header = "---------- MODULE Solution ----------"

    assert upstream.count(old_header) == 1
    source_candidate = upstream.replace(old_header, new_header, 1)
    assert source_candidate.count(new_header) == 1
    assert source_candidate.replace(new_header, old_header, 1) == upstream
