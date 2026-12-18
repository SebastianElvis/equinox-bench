"""Each negative control must make one change, and its outcome must be exact."""

from __future__ import annotations

import pytest

from tla_agent_bench.evaluator import Check
from tla_agent_bench.tla.behavior import ObservableBehaviorContract
from tla_agent_bench.tla.controls import (
    FOREIGN_NUMBER,
    FOREIGN_STRING,
    BehaviorControl,
    control_next_definition,
    foreign_value,
)
from tla_agent_bench.tla.source_copy import SOURCE_DEFINITION_PREFIX
from tla_dataset_curator.calibrate_behavior_controls import (
    Evidence,
    Outcome,
    check_evidence,
    control_outcome,
    summarize,
)


def _contract(**update: object) -> ObservableBehaviorContract:
    return ObservableBehaviorContract(
        source_module="Tiny", variables=["V1", "V2"], **update
    )


KEY = "CHOOSE controlKey \\in DOMAIN x : TRUE"


@pytest.mark.parametrize(
    ("value", "expression"),
    [
        ('"idle"', FOREIGN_STRING),
        ("TRUE", "~x"),
        ("-3", str(FOREIGN_NUMBER)),
        ("n1", FOREIGN_STRING),
        ('<<"a", "b">>', f"[x EXCEPT ![1] = {FOREIGN_STRING}]"),
        ("[f |-> 0, g |-> 1]", f'[x EXCEPT !["f"] = {FOREIGN_NUMBER}]'),
        ('(n1 :> "a" @@ n2 :> "b")', f"[x EXCEPT ![{KEY}] = {FOREIGN_STRING}]"),
        ("( <<1, 2>> :> FALSE )", f"[x EXCEPT ![{KEY}] = ~x[{KEY}]]"),
        ("(a1 :> None)", f"[x EXCEPT ![{KEY}] = {FOREIGN_STRING}]"),
    ],
)
def test_a_foreign_value_keeps_the_type(value: str, expression: str) -> None:
    assert foreign_value(value, "x").expression == expression


@pytest.mark.parametrize("value", ["{}", "{1, 2}", "1..3", "<<>>"])
def test_a_foreign_collection_is_larger_than_a_protocol_value(value: str) -> None:
    """TLC compares the sizes first, so it compares no two types."""

    assert foreign_value(value, "x").expression.count("TlaAgentBenchControl") == 11


def test_an_unknown_value_is_an_error() -> None:
    with pytest.raises(ValueError, match="unsupported initial value"):
        foreign_value("@@", "x")


def test_the_omission_keeps_only_stuttering_steps() -> None:
    assert control_next_definition(
        BehaviorControl.OMIT_NONSTUTTERING_BEHAVIOR, _contract(), {}
    ).split() == ["UNCHANGED", "<<V1,", "V2>>"]


def test_the_addition_prefers_a_value_that_tlc_can_compare() -> None:
    definition = control_next_definition(
        BehaviorControl.ADD_FOREIGN_STEP,
        _contract(wrapper_init_operator_path=["O1"]),
        {"V1": "{}", "V2": '"idle"'},
    )

    assert (
        f'V2 = "idle" /\\ V2\' = {FOREIGN_STRING} /\\ UNCHANGED <<V1>>' in definition
    )
    assert f"~(V2 = {FOREIGN_STRING}) /\\ {SOURCE_DEFINITION_PREFIX}Next" in definition


def test_a_value_without_a_literal_changes_in_an_initial_state() -> None:
    definition = control_next_definition(
        BehaviorControl.ADD_FOREIGN_STEP,
        _contract(wrapper_init_operator_path=["O1"]),
        {"V1": "{}", "V2": "n1"},
    )

    assert f"O1 /\\ V2' = {FOREIGN_STRING}" in definition


def test_a_boolean_is_the_last_choice() -> None:
    """A protocol step can flip a Boolean, so the control could equal the source."""

    definition = control_next_definition(
        BehaviorControl.ADD_FOREIGN_STEP, _contract(), {"V1": "FALSE", "V2": "{}"}
    )

    assert "V1'" not in definition


def test_a_control_rejects_an_adapter_that_selects_another_next_operator() -> None:
    with pytest.raises(ValueError, match="another candidate next-state operator"):
        control_next_definition(
            BehaviorControl.OMIT_NONSTUTTERING_BEHAVIOR,
            _contract(wrapper_next_operator_path=["O2"]),
            {},
        )


@pytest.mark.parametrize(
    ("check", "expected"),
    [
        (None, Evidence.NOT_RUN),
        ({"verdict": "fail", "checks_run": 0}, Evidence.NOT_RUN),
        ({"verdict": "pass", "checks_run": 1}, Evidence.AGREEMENT),
        ({"verdict": "resource_limit", "checks_run": 1}, Evidence.RESOURCE_LIMIT),
        (
            {"verdict": "infrastructure_error", "checks_run": 1},
            Evidence.INFRASTRUCTURE_ERROR,
        ),
        (
            {
                "verdict": "fail",
                "checks_run": 1,
                "diagnostics": {"tlc": {"violation": "safety", "exit_code": 12}},
            },
            Evidence.DIFFERENCE,
        ),
        (
            {
                "verdict": "fail",
                "checks_run": 1,
                "diagnostics": {"tlc": {"violation": None, "exit_code": 75}},
            },
            Evidence.EVALUATION_ERROR,
        ),
        (
            {
                "verdict": "fail",
                "checks_run": 1,
                "diagnostics": {"trace_inclusion": {"included": False}},
            },
            Evidence.DIFFERENCE,
        ),
    ],
)
def test_an_evaluation_error_is_not_a_behavior_difference(
    check: dict | None, expected: Evidence
) -> None:
    assert check_evidence(check) is expected


@pytest.mark.parametrize(
    ("target", "other", "expected"),
    [
        (Evidence.DIFFERENCE, Evidence.AGREEMENT, Outcome.REJECTED),
        (Evidence.DIFFERENCE, Evidence.RESOURCE_LIMIT, Outcome.REJECTED),
        (Evidence.DIFFERENCE, Evidence.DIFFERENCE, Outcome.WRONG_REASON),
        (Evidence.DIFFERENCE, Evidence.INFRASTRUCTURE_ERROR, Outcome.NO_VERDICT),
        (Evidence.EVALUATION_ERROR, Evidence.AGREEMENT, Outcome.WRONG_REASON),
        (Evidence.AGREEMENT, Evidence.DIFFERENCE, Outcome.MISSED),
        (Evidence.AGREEMENT, Evidence.AGREEMENT, Outcome.MISSED),
        (Evidence.AGREEMENT, Evidence.RESOURCE_LIMIT, Outcome.MISSED),
        (Evidence.RESOURCE_LIMIT, Evidence.AGREEMENT, Outcome.NO_VERDICT),
        (Evidence.NOT_RUN, Evidence.NOT_RUN, Outcome.NO_VERDICT),
    ],
)
def test_the_target_check_decides_the_outcome(
    target: Evidence, other: Evidence, expected: Outcome
) -> None:
    evidence = {Check.REQUIRED_BEHAVIOR: other, Check.EXTRA_BEHAVIOR: target}

    assert (
        control_outcome(Check.EXTRA_BEHAVIOR, evidence, baseline_passed=True)
        is expected
    )
    assert (
        control_outcome(Check.EXTRA_BEHAVIOR, evidence, baseline_passed=False)
        is Outcome.NO_BASELINE
    )


def test_the_summary_separates_coverage_from_the_rejection_rate() -> None:
    records = [
        {
            "control": BehaviorControl.OMIT_NONSTUTTERING_BEHAVIOR.value,
            "outcome": outcome.value,
        }
        for outcome in (
            Outcome.REJECTED,
            Outcome.REJECTED,
            Outcome.MISSED,
            Outcome.NO_VERDICT,
        )
    ]
    summary = summarize(records)

    omission = summary["omit_nonstuttering_behavior"]
    assert omission["decided"] == 3
    assert omission["verdict_coverage"] == pytest.approx(3 / 4)
    assert omission["rejection_rate"] == pytest.approx(2 / 3)
    assert summary["add_foreign_step"]["verdict_coverage"] is None
