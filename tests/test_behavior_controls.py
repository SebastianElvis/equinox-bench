"""The behavior controls must make one explicit directional change."""

from __future__ import annotations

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


def _contract() -> ObservableBehaviorContract:
    return ObservableBehaviorContract(
        source_module="Tiny",
        variables=["value"],
        source_init_operator_path=["Init"],
        source_next_operator_path=["Next"],
    )


def test_omitted_behavior_control_disables_nonstuttering_steps() -> None:
    generated = source_derived_control(
        SOURCE,
        _contract(),
        BehaviorControl.OMIT_NONSTUTTERING_BEHAVIOR,
    )

    assert f"{CONTROL_NEXT_OPERATOR} == FALSE" in generated.candidate
    assert generated.contract.wrapper_next_operator_path == [
        CONTROL_NEXT_OPERATOR
    ]
    assert "---- MODULE Solution ----" in generated.candidate


def test_extra_behavior_control_adds_a_finite_initial_state_change() -> None:
    generated = source_derived_control(
        SOURCE,
        _contract(),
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


def test_control_operator_collision_fails_explicitly() -> None:
    source = SOURCE.replace(
        "Next == value' = 1",
        f"{CONTROL_NEXT_OPERATOR} == TRUE\n\nNext == value' = 1",
    )

    with pytest.raises(ValueError, match="already declares"):
        source_derived_control(
            source,
            _contract(),
            BehaviorControl.ADD_INITIAL_SHAPE_CHANGE,
        )
