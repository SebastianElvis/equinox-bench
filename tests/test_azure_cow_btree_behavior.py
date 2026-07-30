from __future__ import annotations

from pathlib import Path

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    extract_constant_config,
)
from tla_agent_bench.io import load_model


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/azure-cow-btree-crash-consistency"
SOURCE = (
    PACKAGE
    / "upstream/cmd/unbounded-storage/models/copy-on-write/CowBtreeCrash.tla"
)


def test_cow_btree_behavior_comparison_covers_the_complete_source_state() -> None:
    task, result = validate_intake_task(PACKAGE / "task.yaml")
    contract = load_model(
        PACKAGE / "analysis/behavior-validation/contract.yaml", ObservableBehaviorContract
    )

    assert task.task_id == "azure-cow-btree-crash-consistency"
    assert result["prompt_verified"] is True
    assert contract.source_module == "CowBtreeCrash"
    assert contract.wrapper_module == "Solution"
    assert contract.constants == [
        "Key",
        "Data",
        "LBA",
        "MetaSlots",
        "MaxTxn",
        "NONE",
    ]
    assert contract.variables == ["V1", "V2", "V3", "V4", "V5"]
    assert contract.source_variables == {
        "truth": "V1",
        "durable": "V2",
        "inflight": "V3",
        "next_txn": "V4",
        "loaded_root": "V5",
    }
    assert contract.source_state_constraint == "StateConstraint"
    assert contract.wrapper_state_constraint == "StateConstraint"


def test_cow_btree_scope_retains_two_meta_slots_and_one_leaf() -> None:
    finite_config = (PACKAGE / "analysis/behavior-validation/config.cfg").read_text(encoding="utf-8")
    constants = extract_constant_config(finite_config)

    assert "Key = {k1}" in constants
    assert "Data = {d1}" in constants
    assert "LBA = {m1, m2, l1}" in constants
    assert "MetaSlots = {m1, m2}" in constants
    assert "MaxTxn = 1" in constants
    assert "NONE = NONE" in constants
    assert "SPECIFICATION" not in constants
    assert "INVARIANT" not in constants


def test_cow_btree_gold_wrapper_is_a_module_header_rename_only() -> None:
    source_text = SOURCE.read_text(encoding="utf-8")
    old_header = "MODULE CowBtreeCrash"
    new_header = "MODULE Solution"

    assert source_text.count(old_header) == 1
    source_candidate = source_text.replace(old_header, new_header, 1)
    assert source_candidate.count(new_header) == 1
    assert source_candidate.replace(new_header, old_header, 1) == source_text
    assert "\nCrash ==" in source_text
    assert "\nRecover ==" in source_text
    assert "\nRebuild ==" in source_text
