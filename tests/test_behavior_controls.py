"""The behavior controls must make one explicit directional change."""

from __future__ import annotations

from pathlib import Path

import pytest

from tla_agent_bench.tla.behavior import ObservableBehaviorContract
from tla_agent_bench.tla.controls import (
    CONTROL_NEXT_OPERATOR,
    BehaviorControl,
    source_derived_control,
)


SOURCE = """---- MODULE Tiny ----
VARIABLE value

Init == value = 0

Next == value' = 1
====
"""


def _source(tmp_path: Path, text: str = SOURCE) -> Path:
    path = tmp_path / "Tiny.tla"
    path.write_text(text, encoding="utf-8")
    return path


def _contract() -> ObservableBehaviorContract:
    return ObservableBehaviorContract(
        source_module="Tiny",
        variables=["value"],
        source_init_operator_path=["Init"],
        source_next_operator_path=["Next"],
    )


def test_omitted_behavior_control_disables_nonstuttering_steps(tmp_path: Path) -> None:
    generated = source_derived_control(
        _source(tmp_path),
        _contract(),
        BehaviorControl.OMIT_NONSTUTTERING_BEHAVIOR,
    )

    assert f"{CONTROL_NEXT_OPERATOR} == FALSE" in generated.candidate
    assert generated.contract.wrapper_next_operator_path == [
        CONTROL_NEXT_OPERATOR
    ]
    assert "---- MODULE Solution ----" in generated.candidate


def test_extra_behavior_control_adds_a_finite_initial_state_change(tmp_path: Path) -> None:
    contract = _contract().model_copy(
        update={
            "wrapper_state_constraint": "Bounded",
            "wrapper_state_constraints": ["Typed"],
        }
    )
    generated = source_derived_control(
        _source(tmp_path),
        contract,
        BehaviorControl.ADD_INITIAL_SHAPE_CHANGE,
    )

    assert (
        f"{CONTROL_NEXT_OPERATOR} == (Next) \\/\n"
        "    /\\ Init\n"
        "    /\\ value' = <<value>>"
        in generated.candidate
    )
    assert generated.candidate.index(CONTROL_NEXT_OPERATOR) < (
        generated.candidate.rindex("====")
    )
    assert generated.contract.wrapper_state_constraint is None
    assert generated.contract.wrapper_state_constraints == []


def test_control_operator_collision_fails_explicitly(tmp_path: Path) -> None:
    source = SOURCE.replace(
        "Next == value' = 1",
        f"{CONTROL_NEXT_OPERATOR} == TRUE\n\nNext == value' = 1",
    )

    with pytest.raises(ValueError, match="already declares"):
        source_derived_control(
            _source(tmp_path, source),
            _contract(),
            BehaviorControl.ADD_INITIAL_SHAPE_CHANGE,
        )
