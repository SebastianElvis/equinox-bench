from __future__ import annotations

from pathlib import Path

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    extract_constant_config,
)
from tla_agent_bench.io import load_model


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/azure-bufferpool-wake-before-release-wedge"
SOURCE = (
    PACKAGE
    / "upstream/cmd/unbounded-storage/models/bufferpool-singleflight/"
    "BufferpoolSingleflight.tla"
)


def test_bufferpool_wedge_behavior_comparison_covers_the_complete_source_state() -> None:
    task, result = validate_intake_task(PACKAGE / "hidden-eval-data/manifest.yaml")
    contract = load_model(
        PACKAGE / "hidden-eval-data/source-adapter.yaml", ObservableBehaviorContract
    )

    assert task.task_id == "azure-bufferpool-wake-before-release-wedge"
    assert result["prompt_verified"] is True
    assert contract.source_module == "BufferpoolSingleflight"
    assert contract.wrapper_module == "Solution"
    assert contract.constants == [
        "Tasks",
        "Keys",
        "P",
        "StripePages",
        "MaxCancels",
        "ReleaseBeforeWake",
        "PreserveOnCancel",
        "NONE",
    ]
    assert contract.variables == [
        "st",
        "tkey",
        "ss",
        "ldr",
        "slotPage",
        "orphanPage",
        "parked",
        "freeCount",
        "waitQ",
        "holds",
        "teePending",
        "cancels",
    ]
    assert contract.source_state_constraint == "StateConstraint"
    assert contract.wrapper_state_constraint == "StateConstraint"


def test_bufferpool_wedge_scope_selects_the_source_defined_false_branch() -> None:
    finite_config = (PACKAGE / "hidden-eval-data/behavior.cfg").read_text(encoding="utf-8")
    constants = extract_constant_config(finite_config)

    assert "Tasks = {t1, t2}" in constants
    assert "Keys = {k1}" in constants
    assert "P = 1" in constants
    assert "StripePages = 1" in constants
    assert "MaxCancels = 1" in constants
    assert "ReleaseBeforeWake = FALSE" in constants
    assert "PreserveOnCancel = FALSE" in constants
    assert "SPECIFICATION" not in constants
    assert "INVARIANT" not in constants


def test_gold_wrapper_is_a_module_header_rename_only() -> None:
    source_text = SOURCE.read_text(encoding="utf-8")
    old_header = "---- MODULE BufferpoolSingleflight ----"
    new_header = "---- MODULE Solution ----"

    assert source_text.count(old_header) == 1
    source_candidate = source_text.replace(old_header, new_header, 1)
    assert source_candidate.count(new_header) == 1
    assert source_candidate.replace(new_header, old_header, 1) == source_text
    assert "ReleaseBeforeWake = FALSE" in source_text
    assert "PreserveOnCancel = FALSE" in source_text
    assert "DrainOrphan(k)" in source_text
