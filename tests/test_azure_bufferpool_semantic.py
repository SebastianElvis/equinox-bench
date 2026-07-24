from __future__ import annotations

from pathlib import Path

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.task_semantic import (
    ObservableSemanticContract,
    extract_constant_config,
)
from tla_agent_bench.io import load_model


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/azure-bufferpool-wake-before-release-wedge"
ORACLE = (
    PACKAGE
    / "upstream/cmd/unbounded-storage/models/bufferpool-singleflight/"
    "BufferpoolSingleflight.tla"
)


def test_bufferpool_wedge_sidecar_covers_the_complete_upstream_state() -> None:
    task, result = validate_intake_task(PACKAGE / "task.yaml")
    contract = load_model(
        PACKAGE / "analysis/semantic-validation/contract.yaml", ObservableSemanticContract
    )

    assert task.task_id == "azure-bufferpool-wake-before-release-wedge"
    assert result["prompt_verified"] is True
    assert contract.oracle_module == "BufferpoolSingleflight"
    assert contract.candidate_module == "Solution"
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
    assert contract.oracle_state_constraint == "StateConstraint"
    assert contract.candidate_state_constraint == "StateConstraint"


def test_bufferpool_wedge_scope_selects_the_source_defined_false_branch() -> None:
    finite_config = (PACKAGE / "analysis/semantic-validation/config.cfg").read_text(encoding="utf-8")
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


def test_gold_candidate_is_a_module_header_rename_only() -> None:
    oracle = ORACLE.read_text(encoding="utf-8")
    old_header = "---- MODULE BufferpoolSingleflight ----"
    new_header = "---- MODULE Solution ----"

    assert oracle.count(old_header) == 1
    gold = oracle.replace(old_header, new_header, 1)
    assert gold.count(new_header) == 1
    assert gold.replace(new_header, old_header, 1) == oracle
    assert "ReleaseBeforeWake = FALSE" in oracle
    assert "PreserveOnCancel = FALSE" in oracle
    assert "DrainOrphan(k)" in oracle
