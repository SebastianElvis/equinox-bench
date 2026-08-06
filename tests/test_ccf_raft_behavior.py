from __future__ import annotations

from pathlib import Path

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    extract_constant_config,
)
from tla_agent_bench.io import load_model


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/ccf-raft-model-checking"
SOURCE = PACKAGE / "upstream/tla/consensus/MCccfraft.tla"


def test_ccf_behavior_contract_covers_the_complete_checker_state() -> None:
    task, result = validate_intake_task(PACKAGE / "hidden-eval-data/manifest.yaml")
    contract = load_model(
        PACKAGE / "hidden-eval-data/source-adapter.yaml", ObservableBehaviorContract
    )

    assert task.task_id == "ccf-raft-model-checking"
    assert result["prompt_verified"] is True
    assert contract.source_module == "MCccfraft"
    assert contract.init_operator == "Init"
    assert contract.next_operator == "Next"
    assert contract.shared_scope_module == "CCFRaftBehaviorScope"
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


def test_ccf_behavior_scope_is_one_node_and_preserves_source_modules() -> None:
    finite_config = (PACKAGE / "hidden-eval-data/behavior.cfg").read_text(encoding="utf-8")
    constants = extract_constant_config(finite_config)
    scope = (PACKAGE / "hidden-eval-data/CCFRaftBehaviorScope.tla").read_text(
        encoding="utf-8"
    )

    assert "Servers = {n1}" in constants
    assert "currentTerm[i] <= 2" in scope
    assert "Len(log[i]) <= 3" in scope
    assert "Len(messages[i]) <= 1" in scope
    assert "SPECIFICATION" not in constants
    assert "INVARIANT" not in constants


def test_ccf_gold_wrapper_is_a_module_header_rename_only() -> None:
    source_text = SOURCE.read_text(encoding="utf-8")
    old_header = "---------- MODULE MCccfraft ----------"
    new_header = "---------- MODULE Solution ----------"

    assert source_text.count(old_header) == 1
    source_candidate = source_text.replace(old_header, new_header, 1)
    assert source_candidate.count(new_header) == 1
    assert source_candidate.replace(new_header, old_header, 1) == source_text
