"""The CCF abstract-consensus behavior scope must resolve every config name.

The finite configuration of this task binds five names. Three are constants
that `abs.tla` declares. Two are operators: `Seq` comes from the Sequences
standard module and `TypeOK` comes from `abs.tla`. The behavior wrapper is the
root module that TLC reads, so the wrapper must declare or define every one of
those names. A name the wrapper misses makes TLC stop before it compares any
behavior, and the evaluator then reports an infrastructure error instead of a
protocol verdict.
"""

from __future__ import annotations

import re
from pathlib import Path

from tla_agent_bench.io import load_model
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    render_behavior_config,
    render_refinement_wrapper,
)


ROOT = Path(__file__).resolve().parents[1]
TASK = ROOT / "dataset/tasks/ccf-abstract-consensus"

# Each expression is the exact right side of the named MCabs operator.
SCOPE_OPERATORS = {
    "MaxExtend": "3",
    "MCTerms": "2..4",
    "MCServers": "{NodeOne, NodeTwo, NodeThree}",
    "MCStartTerm": "Min(MCTerms)",
    "MCSeq": "BoundedSeq(S, MaxExtend)",
    "MCTypeOK": "V1 \\in [Servers -> BoundedSeq(Terms, 4 + MaxExtend)]",
}


def _contract() -> ObservableBehaviorContract:
    return load_model(
        TASK / "hidden-eval-data/source-adapter.yaml", ObservableBehaviorContract
    )


def _finite_config() -> str:
    return (TASK / "hidden-eval-data/behavior.cfg").read_text(encoding="utf-8")


def test_contract_copies_the_source_finite_scope() -> None:
    contract = _contract()

    assert contract.config_scope_extends == ["FiniteSetsExt", "SequencesExt"]
    assert contract.config_scope_operators == SCOPE_OPERATORS
    # TLA+ needs a definition before its use, so the order matters.
    assert list(contract.config_scope_operators) == list(SCOPE_OPERATORS)
    assert contract.config_scope_operator_parameters == {"MCSeq": ["S"]}
    assert contract.config_scope_substitutions == {
        "Servers": "MCServers",
        "StartTerm": "MCStartTerm",
        "Terms": "MCTerms",
    }
    assert contract.exported_operator_substitutions == {
        "Seq": "MCSeq",
        "TypeOK": "MCTypeOK",
    }


def test_wrapper_defines_every_name_the_finite_config_binds() -> None:
    contract = _contract()
    wrapper = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module=contract.source_module,
        target_module=contract.wrapper_module,
        contract=contract,
    )

    assert "EXTENDS TLC, Naturals, FiniteSetsExt, SequencesExt" in wrapper
    for name in ("NodeOne", "NodeTwo", "NodeThree", "Servers", "StartTerm", "Terms"):
        assert re.search(rf"CONSTANTS .*\b{name}\b", wrapper)
    assert "MaxExtend == 3" in wrapper
    assert "MCSeq(S) == BoundedSeq(S, MaxExtend)" in wrapper
    assert (
        "MCTypeOK == V1 \\in [Servers -> BoundedSeq(Terms, 4 + MaxExtend)]"
        in wrapper
    )
    # The wrapper reads the observable variable under its public alias.
    assert "cLogs" not in wrapper.split("Source == INSTANCE", maxsplit=1)[0]


def test_config_qualifies_both_operator_overrides() -> None:
    contract = _contract()
    rendered = render_behavior_config(
        _finite_config(),
        declared_constants=contract.constants,
        instantiated_modules=(contract.source_module, contract.wrapper_module),
        exported_operator_substitutions=contract.exported_operator_substitutions,
        config_scope_substitutions=contract.config_scope_substitutions,
    )

    for name, target in (("Seq", "MCSeq"), ("TypeOK", "MCTypeOK")):
        assert f"{name} <- [MCabs] {target}" in rendered
        assert f"{name} <- [Solution] {target}" in rendered
        assert not re.search(rf"(?m)^\s*{name} <- {target}\s*$", rendered)
    # A constant binding stays unqualified. TLC resolves it in the wrapper.
    for name, target in (
        ("Servers", "MCServers"),
        ("Terms", "MCTerms"),
        ("StartTerm", "MCStartTerm"),
    ):
        assert re.search(rf"(?m)^\s*{name} <- {target}\s*$", rendered)
