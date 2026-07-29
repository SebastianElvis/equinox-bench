from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
import yaml

from tla_agent_bench.tla.semantics import (
    ModuleScopedOperatorOverride,
    ObservableSemanticContract,
    _classify_tlc,
    _module_state_variables,
    evaluate_task_semantics,
    extract_constant_config,
    render_graph_config,
    render_graph_wrapper,
    render_refinement_wrapper,
    render_semantic_config,
    validate_nullary_operator_overrides,
)
from tla_agent_bench.cli import _parser
from tla_agent_bench.models import ProcessResult


def _contract() -> ObservableSemanticContract:
    return ObservableSemanticContract(
        upstream_module="Protocol",
        constants=["Node"],
        variables=["messages", "state"],
        upstream_state_constraint="Bounded",
    )


def test_contract_accepts_numeric_prefix_tla_module_name() -> None:
    contract = ObservableSemanticContract(
        upstream_module="2PCwithBTM",
        variables=["state"],
    )

    assert contract.upstream_module == "2PCwithBTM"


def test_contract_rejects_pure_numeric_module_name() -> None:
    with pytest.raises(ValueError):
        ObservableSemanticContract(upstream_module="123", variables=["state"])


def test_extract_constant_config_drops_upstream_verdict_directives() -> None:
    original = """\
CONSTANTS
  Node = {n1, n2}
  Nil = Nil
Init <- ModelInit

SPECIFICATION UpstreamSpec
INVARIANT UpstreamSafety
PROPERTY UpstreamLiveness
CONSTRAINT Bounded
"""

    extracted = extract_constant_config(original)
    rendered = render_semantic_config(original, state_constraint="Bounded")

    assert "Node = {n1, n2}" in extracted
    assert "Init <- ModelInit" in extracted
    assert "SPECIFICATION UpstreamSpec" not in extracted
    assert "UpstreamSafety" not in rendered
    assert "UpstreamLiveness" not in rendered
    assert "SPECIFICATION Spec" in rendered
    assert "INVARIANT SemanticAgreement" in rendered
    assert "CONSTRAINT SemanticStateConstraint" in rendered


def _write_module(path: Path, name: str, body: str) -> Path:
    path.write_text(f"---- MODULE {name} ----\n{body}\n====\n", encoding="utf-8")
    return path


def test_state_variables_include_transitive_extends_and_plain_instance(
    tmp_path: Path,
) -> None:
    history = _write_module(
        tmp_path / "History.tla", "History", "VARIABLE history"
    )
    ledger = _write_module(
        tmp_path / "Ledger.tla", "Ledger", "INSTANCE History\nVARIABLE ledger, auxiliary"
    )
    root = _write_module(tmp_path / "Root.tla", "Root", "EXTENDS Ledger")

    assert _module_state_variables(
        root,
        ["history", "ledger"],
        available_modules=[history, ledger],
    ) == ["auxiliary", "history", "ledger"]


def test_state_variable_closure_rejects_ambiguous_reachable_module(
    tmp_path: Path,
) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    dep1 = _write_module(first / "Dep.tla", "Dep", "VARIABLE state")
    dep2 = _write_module(second / "Dep.tla", "Dep", "VARIABLE state")
    root = _write_module(tmp_path / "Root.tla", "Root", "EXTENDS Dep")

    with pytest.raises(ValueError, match="ambiguous reachable module Dep"):
        _module_state_variables(root, ["state"], available_modules=[dep1, dep2])


def test_state_variable_closure_ignores_unreachable_declarations(
    tmp_path: Path,
) -> None:
    dep = _write_module(tmp_path / "Dep.tla", "Dep", "VARIABLE state")
    unused = _write_module(
        tmp_path / "Unused.tla", "Unused", "VARIABLE malformed("
    )
    root = _write_module(tmp_path / "Root.tla", "Root", "EXTENDS Dep")

    assert _module_state_variables(
        root, ["state"], available_modules=[dep, unused]
    ) == ["state"]


def test_state_variable_closure_rejects_ambiguous_declaration_owners(
    tmp_path: Path,
) -> None:
    left = _write_module(tmp_path / "Left.tla", "Left", "VARIABLE state")
    right = _write_module(tmp_path / "Right.tla", "Right", "VARIABLE state")
    root = _write_module(tmp_path / "Root.tla", "Root", "EXTENDS Left, Right")

    with pytest.raises(ValueError, match="ambiguous.*state-variable.*state"):
        _module_state_variables(root, ["state"], available_modules=[left, right])


def test_wrapper_checks_initial_and_step_inclusion_without_text_similarity() -> None:
    wrapper = render_refinement_wrapper(
        module_name="SemanticUpstreamToWrapper",
        source_module="Protocol",
        target_module="Solution",
        contract=_contract(),
        source_state_constraint="Bounded",
    )

    assert "Source == INSTANCE Protocol" in wrapper
    assert "Target == INSTANCE Solution" in wrapper
    assert "semanticViolation = ~Target!Init" in wrapper
    assert "semanticViolation' = (semanticViolation \\/ ~" in wrapper
    assert "Source!Next \\/ UNCHANGED observableVars" in wrapper
    assert "Target!Next \\/ UNCHANGED observableVars" in wrapper
    assert "SemanticAgreement == ~semanticViolation" in wrapper
    assert "SemanticStateConstraint == Source!Bounded" in wrapper
    assert "Node <- Node" in wrapper
    assert "messages <- messages" in wrapper


def test_graph_wrapper_binds_auxiliary_state_without_sharing_it() -> None:
    contract = ObservableSemanticContract(
        upstream_module="Protocol",
        wrapper_module="Solution",
        constants=["Node"],
        variables=["state"],
    )
    wrapper = render_graph_wrapper(
        module_name="SemanticWrapperGraph",
        protocol_module="Solution",
        state_variables=["history", "state"],
        contract=contract,
        state_constraint=None,
    )
    config = render_graph_config(
        "CONSTANT Node = n1\nSPECIFICATION WrapperSpec\n",
        contract=contract,
        protocol_module="Solution",
        state_constraint=None,
    )
    assert "VARIABLES history, state" in wrapper
    assert "Model == INSTANCE Solution" in wrapper
    assert "history <- history" in wrapper
    assert "state <- state" in wrapper
    assert "GraphInit == Model!Init" in wrapper
    assert "GraphNext == Model!Next" in wrapper
    assert "SPECIFICATION" not in config
    assert "INVARIANT SemanticAgreement" not in config
    assert "INIT GraphInit" in config
    assert "NEXT GraphNext" in config


def test_wrapper_preserves_parameterized_constant_signatures() -> None:
    contract = ObservableSemanticContract(
        upstream_module="Protocol",
        constants=["Node", "Lookup", "Combine"],
        parameterized_constant_arities={"Lookup": 1, "Combine": 2},
        variables=["state"],
    )

    wrapper = render_refinement_wrapper(
        module_name="SemanticUpstreamToWrapper",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )
    config = render_semantic_config(
        """\
CONSTANTS
  Node = n1
  Lookup <- FiniteLookup
  Combine <- FiniteCombine
""",
        declared_constants=contract.constants,
        parameterized_constant_arities=contract.parameterized_constant_arities,
    )

    assert "CONSTANTS Node, Lookup(_), Combine(_, _)" in wrapper
    assert "Lookup <- Lookup" in wrapper
    assert "Combine <- Combine" in wrapper
    assert "Lookup <- FiniteLookup" in config


@pytest.mark.parametrize(
    ("config", "message"),
    [
        ("CONSTANT Lookup = FiniteLookup", "must use an operator '<-' binding"),
        ("CONSTANT Lookup <- [x \\in S |-> x]", "simple operator identifier"),
        ("", "must bind parameterized constant Lookup"),
    ],
)
def test_parameterized_constant_bindings_reports_explicit_error(
    config: str,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        render_semantic_config(
            config,
            declared_constants=["Lookup"],
            parameterized_constant_arities={"Lookup": 1},
        )


def test_parameterized_constant_signatures_must_match_declared_constants() -> None:
    with pytest.raises(ValueError, match="must name declared constants"):
        ObservableSemanticContract(
            upstream_module="Protocol",
            constants=["Node"],
            parameterized_constant_arities={"Lookup": 1},
            variables=["state"],
        )

    for invalid_arity in (0, -1, True, "1"):
        with pytest.raises(ValueError):
            ObservableSemanticContract(
                upstream_module="Protocol",
                constants=["Lookup"],
                parameterized_constant_arities={"Lookup": invalid_arity},
                variables=["state"],
            )


def test_wrapper_can_use_a_shared_evaluator_scope_module() -> None:
    contract = ObservableSemanticContract(
        upstream_module="Protocol",
        constants=["Node"],
        variables=["state"],
        shared_scope_module="FiniteScope",
        shared_scope_state_constraint="StateConstraint",
    )

    wrapper = render_refinement_wrapper(
        module_name="SemanticUpstreamToWrapper",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )

    assert "INSTANCE FiniteScope" in wrapper
    assert "Node <- Node" in wrapper
    assert "state <- state" in wrapper
    assert "SemanticStateConstraint == StateConstraint" in wrapper
    assert "Source!StateConstraint" not in wrapper


def test_adapter_propagates_audited_nullary_operator_overrides() -> None:
    contract = ObservableSemanticContract(
        upstream_module="Protocol",
        constants=["Node"],
        variables=["state"],
        nullary_operator_overrides={
            "Faded": "FiniteFaded",
            "Empty": "FiniteEmpty",
        },
    )

    wrapper = render_refinement_wrapper(
        module_name="SemanticUpstreamToWrapper",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )
    config = render_semantic_config(
        """\
CONSTANTS
  Node = n1
  Faded = FiniteFaded
  Empty = FiniteEmpty
""",
        nullary_operator_overrides=contract.nullary_operator_overrides,
        declared_constants=contract.constants,
        instantiated_modules=("Protocol", "Solution"),
    )

    assert (
        "CONSTANTS Node, SemanticOverride_Faded, SemanticOverride_Empty"
        in wrapper
    )
    assert "Faded <- Faded" not in wrapper
    assert "Empty <- Empty" not in wrapper
    assert "SemanticOverride_Faded = FiniteFaded" in config
    assert "SemanticOverride_Empty = FiniteEmpty" in config
    assert (
        "Faded <- [Protocol] SemanticOverride_Faded"
        in config
    )
    assert (
        "Faded <- [Solution] SemanticOverride_Faded"
        in config
    )
    assert "Empty <- [Protocol] SemanticOverride_Empty" in config
    assert "Empty <- [Solution] SemanticOverride_Empty" in config


def test_contract_accepts_literal_nullary_operator_override_value() -> None:
    contract = ObservableSemanticContract(
        upstream_module="Protocol",
        variables=["state"],
        nullary_operator_overrides={"None": '"none"'},
    )

    assert contract.nullary_operator_overrides == {"None": '"none"'}


@pytest.mark.parametrize(
    "value",
    ["", " FiniteValue", "FiniteValue\nOther", "FiniteValue \\* comment"],
)
def test_contract_rejects_unsafe_nullary_operator_override_value(
    value: str,
) -> None:
    with pytest.raises(ValueError, match="unsafe nullary operator override value"):
        ObservableSemanticContract(
            upstream_module="Protocol",
            variables=["state"],
            nullary_operator_overrides={"None": value},
        )


def test_module_scoped_operator_override_is_kept_exact() -> None:
    override = ModuleScopedOperatorOverride(
        module="ProtocolCore",
        expression="{0, 1, 2}",
    )
    original = """\
CONSTANTS
  Node = n1
  Epochs = [ProtocolCore]{0, 1, 2}
"""
    rendered = render_semantic_config(
        original,
        module_scoped_operator_overrides={"Epochs": override},
        declared_constants=["Node"],
    )

    assert "Epochs = [ProtocolCore]{0, 1, 2}" in rendered
    assert "SemanticOverride_Epochs" not in rendered


def test_module_scoped_operator_override_fails_on_rhs_change() -> None:
    override = ModuleScopedOperatorOverride(
        module="ProtocolCore",
        expression="{0, 1, 2}",
    )
    with pytest.raises(ValueError, match="must equal"):
        render_semantic_config(
            "CONSTANT Epochs = [ProtocolCore]{0, 1}",
            module_scoped_operator_overrides={"Epochs": override},
            declared_constants=[],
        )


@pytest.mark.parametrize("expression", ["", "{0}\nNext == TRUE", "{0} \\* bad"])
def test_module_scoped_operator_override_rejects_unsafe_expression(
    expression: str,
) -> None:
    with pytest.raises(ValueError, match="unsafe module-scoped"):
        ModuleScopedOperatorOverride(
            module="ProtocolCore",
            expression=expression,
        )


@pytest.mark.parametrize(
    ("config", "overrides", "message"),
    [
        (
            "CONSTANT Node = n1\n",
            {"Faded": "FiniteFaded"},
            "missing nullary operator override Faded",
        ),
        (
            "CONSTANT Faded <- FiniteFaded\n",
            {"Faded": "FiniteFaded"},
            "must use a model-value '=' assignment",
        ),
        (
            "CONSTANT Faded = Other\n",
            {"Faded": "FiniteFaded"},
            "must equal FiniteFaded",
        ),
        (
            "CONSTANTS\n  Faded = FiniteFaded\n  Faded = FiniteFaded\n",
            {"Faded": "FiniteFaded"},
            "exactly once",
        ),
    ],
)
def test_nullary_operator_overrides_reports_explicit_error(
    config: str,
    overrides: dict[str, str],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        validate_nullary_operator_overrides(
            extract_constant_config(config),
            overrides,
            declared_constants=["Node"],
        )


def test_undeclared_root_level_operator_override_fails_closed() -> None:
    with pytest.raises(
        ValueError, match="undeclared root-level finite operator override: Faded"
    ):
        validate_nullary_operator_overrides(
            "CONSTANTS\n  Node = n1\n  Faded = FiniteFaded",
            {},
            declared_constants=["Node"],
        )


def test_audited_config_only_model_values_are_explicit_and_exact() -> None:
    config = "CONSTANTS\n  Node = n1\n  n1 = n1"
    rendered = render_semantic_config(
        config,
        config_model_values={"n1": "n1"},
        declared_constants=["Node"],
    )
    assert "n1 = n1" in rendered

    with pytest.raises(ValueError, match="must equal n1"):
        render_semantic_config(
            "CONSTANTS\n  Node = n1\n  n1 = n2",
            config_model_values={"n1": "n1"},
            declared_constants=["Node"],
        )


def test_wrapper_renders_only_explicit_audited_config_operator_scope() -> None:
    contract = ObservableSemanticContract(
        upstream_module="Protocol",
        constants=["KEY"],
        variables=["state"],
        config_model_values={"k1": "k1", "k2": "k2"},
        config_scope_constants=["k1", "k2"],
        config_scope_operators={
            "Keys": "{k1, k2}",
            "BoundedNat": "0 .. 3",
        },
    )
    wrapper = render_refinement_wrapper(
        module_name="SemanticUpstreamToWrapper",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )

    assert "CONSTANTS KEY, k1, k2" in wrapper
    assert "EXTENDS TLC, Naturals" in wrapper
    assert "Keys == {k1, k2}" in wrapper
    assert "BoundedNat == 0 .. 3" in wrapper
    assert "KEY <- KEY" in wrapper
    assert "k1 <- k1" not in wrapper


def test_wrapper_renders_audited_parameterized_config_environment() -> None:
    contract = ObservableSemanticContract(
        upstream_module="Protocol",
        constants=["Principal", "Lookup"],
        parameterized_constant_arities={"Lookup": 1},
        variables=["state"],
        config_scope_operators={
            "FiniteLookup": "[owner |-> Principal, key |-> item]"
        },
        config_scope_operator_parameters={"FiniteLookup": ["item"]},
    )
    wrapper = render_refinement_wrapper(
        module_name="SemanticUpstreamToWrapper",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )

    assert "Lookup(_)" in wrapper
    assert (
        "FiniteLookup(item) == [owner |-> Principal, key |-> item]"
        in wrapper
    )
    assert "Lookup <- Lookup" in wrapper


def test_semantic_config_qualifies_exported_operator_substitutions() -> None:
    rendered = render_semantic_config(
        """CONSTANTS
  Node = {n1, n2, n3}
  LogIndex <- MCLogIndex
  Nat <- MCNat
""",
        declared_constants=["Node"],
        instantiated_modules=["Protocol", "Solution"],
        exported_operator_substitutions={
            "LogIndex": "MCLogIndex",
            "Nat": "MCNat",
        },
    )

    assert "LogIndex <- [Protocol] MCLogIndex" in rendered
    assert "LogIndex <- [Solution] MCLogIndex" in rendered
    assert "Nat <- [Protocol] MCNat" in rendered
    assert "Nat <- [Solution] MCNat" in rendered
    assert "\n  LogIndex <- MCLogIndex" not in rendered
    assert "\n  Nat <- MCNat" not in rendered


def test_semantic_config_preserves_separate_named_instance_assignment() -> None:
    rendered = render_semantic_config(
        """CONSTANTS
  Ballot <- MCBallot
  Ballot <-[Voting] MCBallot
        """,
        instantiated_modules=["Protocol", "Solution"],
        exported_constant_substitutions={"Ballot": "MCBallot"},
    )

    assert "Ballot <- MCBallot\n" not in rendered
    assert "Ballot <-[Voting] MCBallot" in rendered

    contract = ObservableSemanticContract(
        upstream_module="Protocol",
        constants=[],
        variables=["state"],
        config_scope_operators={"MCBallot": "0..1"},
        exported_constant_substitutions={"Ballot": "MCBallot"},
    )
    wrapper = render_refinement_wrapper(
        module_name="Check",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )
    assert "Ballot <- MCBallot" in wrapper


def test_scope_operators_extend_source_grounded_standard_modules() -> None:
    contract = ObservableSemanticContract(
        upstream_module="Protocol",
        variables=["state"],
        config_scope_extends=["FiniteSets"],
        config_scope_operators={"Majority": "Cardinality({1}) > 0"},
    )

    wrapper = render_refinement_wrapper(
        module_name="Check",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )

    assert "EXTENDS TLC, Naturals, FiniteSets" in wrapper
    assert "Majority == Cardinality({1}) > 0" in wrapper


def test_scope_substitution_accepts_audited_exported_operator() -> None:
    contract = ObservableSemanticContract(
        upstream_module="Protocol",
        constants=["Network"],
        variables=["state"],
        config_scope_extends=["NetworkModel"],
        config_scope_exported_operators=["SmallNetwork"],
        config_scope_substitutions={"Network": "SmallNetwork"},
    )

    wrapper = render_refinement_wrapper(
        module_name="Check",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )

    assert "EXTENDS TLC, Naturals, NetworkModel" in wrapper
    assert "SmallNetwork ==" not in wrapper
    with pytest.raises(ValueError, match="require an audited EXTENDS"):
        ObservableSemanticContract(
            upstream_module="Protocol",
            constants=["Network"],
            variables=["state"],
            config_scope_exported_operators=["SmallNetwork"],
            config_scope_substitutions={"Network": "SmallNetwork"},
        )


def test_source_absent_config_rhs_is_declared_as_an_exact_model_value() -> None:
    contract = ObservableSemanticContract(
        upstream_module="Protocol",
        constants=["Root"],
        variables=["state"],
        config_model_value_substitutions={"Root": "RootVal"},
    )
    wrapper = render_refinement_wrapper(
        module_name="Check",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )
    rendered = render_semantic_config(
        "CONSTANT Root <- RootVal",
        declared_constants=["Root"],
        config_model_value_substitutions={"Root": "RootVal"},
    )

    assert "CONSTANTS Root, RootVal" in wrapper
    assert "Root <- RootVal" in rendered
    assert "RootVal = RootVal" in rendered
    with pytest.raises(ValueError, match="exactly once with '<-'"):
        render_semantic_config(
            "CONSTANT Root <- Wrong",
            config_model_value_substitutions={"Root": "RootVal"},
        )


def test_source_defined_config_rhs_uses_audited_wrapper_scope_operator() -> None:
    contract = ObservableSemanticContract(
        upstream_module="Protocol",
        constants=["Offers"],
        variables=["state"],
        config_scope_operators={"OffersVal": "{{a}, {b}}"},
        config_scope_substitutions={"Offers": "OffersVal"},
    )
    wrapper = render_refinement_wrapper(
        module_name="Check",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )
    rendered = render_semantic_config(
        "CONSTANT Offers <- OffersVal",
        declared_constants=["Offers"],
        config_scope_substitutions={"Offers": "OffersVal"},
    )

    assert "OffersVal == {{a}, {b}}" in wrapper
    assert "Offers <- OffersVal" in rendered
    with pytest.raises(ValueError, match="must name audited scope operators"):
        ObservableSemanticContract(
            upstream_module="Protocol",
            constants=["Offers"],
            variables=["state"],
            config_scope_substitutions={"Offers": "Missing"},
        )


def test_exported_operator_substitutions_reports_explicit_error() -> None:
    with pytest.raises(
        ValueError,
        match="targets must name audited config scope operators or exported operators",
    ):
        ObservableSemanticContract(
            upstream_module="Protocol",
            variables=["state"],
            exported_operator_substitutions={"Nat": "MCNat"},
        )
    with pytest.raises(ValueError, match="unsafe or reserved"):
        ObservableSemanticContract(
            upstream_module="Protocol",
            variables=["state"],
            config_scope_operators={"MCNat": "0 .. 3"},
            exported_operator_substitutions={"Init": "MCNat"},
        )

    contract = ObservableSemanticContract(
        upstream_module="Protocol",
        variables=["state"],
        config_scope_operators={"MCNat": "0 .. 3"},
        exported_operator_substitutions={"Nat": "MCNat"},
    )
    assert contract.exported_operator_substitutions == {"Nat": "MCNat"}

    standard_export_contract = ObservableSemanticContract(
        upstream_module="Protocol",
        variables=["state"],
        config_scope_extends=["FiniteSets"],
        config_scope_exported_operators=["IsFiniteSet"],
        exported_operator_substitutions={
            "IsDenumerableSet": "IsFiniteSet"
        },
    )
    assert standard_export_contract.config_scope_extends == ["FiniteSets"]

    with pytest.raises(ValueError, match="exactly once with '<-'"):
        render_semantic_config(
            "CONSTANT Nat <- WrongNat",
            instantiated_modules=["Protocol", "Solution"],
            exported_operator_substitutions={"Nat": "MCNat"},
        )
    with pytest.raises(ValueError, match="instantiated_modules are required"):
        render_semantic_config(
            "CONSTANT Nat <- MCNat",
            exported_operator_substitutions={"Nat": "MCNat"},
        )


def test_parameterized_config_environment_fails_closed() -> None:
    with pytest.raises(ValueError, match="must name declared scope operators"):
        ObservableSemanticContract(
            upstream_module="Protocol",
            constants=["Lookup"],
            parameterized_constant_arities={"Lookup": 1},
            variables=["state"],
            config_scope_operator_parameters={"Missing": ["item"]},
        )
    with pytest.raises(ValueError, match="nonempty unique parameters"):
        ObservableSemanticContract(
            upstream_module="Protocol",
            constants=["Lookup"],
            parameterized_constant_arities={"Lookup": 1},
            variables=["state"],
            config_scope_operators={"FiniteLookup": "item"},
            config_scope_operator_parameters={"FiniteLookup": []},
        )


@pytest.mark.parametrize(
    "expression",
    ["", "{k1}\nNext == TRUE", "{k1} \\* injected", "===="],
)
def test_contract_rejects_unsafe_config_scope_expression(expression: str) -> None:
    with pytest.raises(ValueError, match="unsafe config scope operator"):
        ObservableSemanticContract(
            upstream_module="Protocol",
            constants=["KEY"],
            variables=["state"],
            config_model_values={"k1": "k1"},
            config_scope_constants=["k1"],
            config_scope_operators={"Keys": expression},
        )


def test_contract_rejects_config_model_value_name_collisions() -> None:
    with pytest.raises(ValueError, match="must be disjoint"):
        ObservableSemanticContract(
            upstream_module="Protocol",
            constants=["Node"],
            variables=["state"],
            config_model_values={"Node": "n1"},
        )


def test_operator_overrides_require_explicit_unique_instance_modules() -> None:
    with pytest.raises(ValueError, match="instantiated_modules are required"):
        render_semantic_config(
            "CONSTANT Faded = FiniteFaded",
            nullary_operator_overrides={"Faded": "FiniteFaded"},
            declared_constants=[],
        )
    with pytest.raises(ValueError, match="nonempty and unique"):
        render_semantic_config(
            "CONSTANT Faded = FiniteFaded",
            nullary_operator_overrides={"Faded": "FiniteFaded"},
            declared_constants=[],
            instantiated_modules=("Protocol", "Protocol"),
        )


@pytest.mark.parametrize("override", ["Node", "state", "Init", "Spec", "Source"])
def test_contract_rejects_override_declaration_and_wrapper_collisions(
    override: str,
) -> None:
    with pytest.raises(ValueError):
        ObservableSemanticContract(
            upstream_module="Protocol",
            constants=["Node"],
            variables=["state"],
            nullary_operator_overrides={override: "FiniteValue"},
        )


def test_contract_rejects_generated_override_binding_collision() -> None:
    with pytest.raises(ValueError, match="generated.*binding collides"):
        ObservableSemanticContract(
            upstream_module="Protocol",
            constants=["SemanticOverride_Faded"],
            variables=["state"],
            nullary_operator_overrides={"Faded": "FiniteFaded"},
        )


def test_tlc_result_classification_is_honest() -> None:
    ok = ProcessResult(command=[], exit_code=0, duration_seconds=0.1)
    mismatch = ProcessResult(
        command=[],
        exit_code=12,
        duration_seconds=0.1,
        stdout="Error: Invariant SemanticAgreement is violated.",
    )
    parse_error = ProcessResult(
        command=[],
        exit_code=1,
        duration_seconds=0.1,
        stderr="Semantic errors:",
    )
    timeout = ProcessResult(
        command=[],
        exit_code=None,
        duration_seconds=1.0,
        timed_out=True,
    )

    assert _classify_tlc(ok) == "pass"
    assert _classify_tlc(mismatch) == "semantic_mismatch"
    assert _classify_tlc(parse_error) == "infrastructure_error"
    assert _classify_tlc(timeout) == "timeout"


def test_contract_rejects_duplicate_or_overlapping_state_names() -> None:
    try:
        ObservableSemanticContract(
            upstream_module="Protocol",
            constants=["Node"],
            variables=["Node"],
        )
    except ValueError as exc:
        assert "disjoint" in str(exc)
    else:
        raise AssertionError("overlapping constant and variable must be rejected")


def test_contract_requires_both_shared_scope_fields() -> None:
    with pytest.raises(ValueError, match="must be declared together"):
        ObservableSemanticContract(
            upstream_module="Protocol",
            variables=["state"],
            shared_scope_module="FiniteScope",
        )


class _FakeToolchain:
    def __init__(self, jar: Path) -> None:
        self.jar = jar
        self.wrappers: list[str] = []

    def sany(self, module: str, cwd: Path, timeout: int = 60) -> ProcessResult:
        self.wrappers.append((cwd / module).read_text(encoding="utf-8"))
        return ProcessResult(
            command=["sany", module], exit_code=0, duration_seconds=0.01
        )

    def tlc(
        self,
        module: str,
        cwd: Path,
        config: str | None,
        timeout: int,
        workers: int = 1,
        **_: object,
    ) -> ProcessResult:
        assert config is not None
        assert "INVARIANT SemanticAgreement" in (cwd / config).read_text(
            encoding="utf-8"
        )
        return ProcessResult(
            command=["tlc", module],
            exit_code=0,
            duration_seconds=0.02,
            states_found=4,
            distinct_states=3,
        )


def _semantic_package(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    package = tmp_path / "task"
    imported = package / "upstream/spec"
    imported.mkdir(parents=True)
    upstream = b"""---- MODULE Protocol ----
CONSTANT Node
VARIABLE state
Init == state = 0
Next == state' = 1 - state
====
"""
    config = b"CONSTANT Node = n1\nSPECIFICATION UpstreamSpec\n"
    readme = b"Protocol description.\n"
    license_text = b"MIT\n"
    (imported / "Protocol.tla").write_bytes(upstream)
    (imported / "Protocol.cfg").write_bytes(config)
    (imported / "README.md").write_bytes(readme)
    (package / "upstream/LICENSE").write_bytes(license_text)

    def local(role: str, path: str, data: bytes) -> dict[str, str]:
        return {
            "role": role,
            "upstream_path": path,
            "local_path": f"upstream/{path}",
            "sha256": hashlib.sha256(data).hexdigest(),
        }

    manifest = {
        "schema_version": "1.0",
        "task_id": "semantic-sample",
        "prompt_version": "1.0",
        "split": "unassigned",
        "domain": "distributed",
        "category": "consensus_smr",
        "source_record": {
            "source_id": "example-protocol",
            "lineage": "semantic-sample",
            "repository": "https://github.com/example/protocol",
            "commit": "0" * 40,
            "root": "spec/Protocol.tla",
            "configs": ["spec/Protocol.cfg"],
            "documents": ["spec/README.md"],
            "module_search_paths": [],
            "license": {
                "identifier": "MIT",
                "url": "https://github.com/example/protocol/blob/main/LICENSE",
                "upstream_path": "LICENSE",
            },
        },
        "local_files": [
            local("license", "LICENSE", license_text),
            local("root", "spec/Protocol.tla", upstream),
            local("config", "spec/Protocol.cfg", config),
            local("document", "spec/README.md", readme),
        ],
        "prompt_path": "prompt.md",
        "curator_status": "prompt_ready",
        "notes": "",
    }
    sections = [
        "Model",
        "State",
        "Communication",
        "Transitions",
        "Faults",
        "Fairness",
        "Properties",
        "Observable Interface",
        "Deliverables",
        "Source record",
    ]
    (package / "prompt.md").write_text(
        "# Task\n\n"
        + "\n\n".join(
            f"## {section}\n\nBased on the source prose for {section}."
            for section in sections
        ),
        encoding="utf-8",
    )
    manifest_path = package / "task.yaml"
    manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
    contract_path = package / "observable-contract.yaml"
    contract_path.write_text(
        yaml.safe_dump(
            {
                "schema_version": "1.0",
                "upstream_module": "Protocol",
                "constants": ["Node"],
                "variables": ["state"],
            }
        ),
        encoding="utf-8",
    )
    wrapper = tmp_path / "wrapper"
    wrapper.mkdir()
    (wrapper / "Solution.tla").write_text(
        """---- MODULE Solution ----
CONSTANT Node
VARIABLE state
Init == state = 0
Next == state' = 1 - state
====
""",
        encoding="utf-8",
    )
    return manifest_path, wrapper, contract_path, imported / "Protocol.cfg"


def test_end_to_end_semantic_pass_is_not_an_official_pass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest, wrapper, contract, config = _semantic_package(tmp_path)
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"semantic test jar")
    monkeypatch.setattr(
        "tla_agent_bench.tla.probe.TLAPLUS_TOOLS_SHA256",
        hashlib.sha256(b"semantic test jar").hexdigest(),
    )
    toolchain = _FakeToolchain(jar)

    result = evaluate_task_semantics(
        manifest, wrapper, contract, config, toolchain, timeout_seconds=11
    )

    assert result["semantic_equivalence_assessed"] is True
    assert result["semantic_pass"] is True
    assert result["official_pass"] is None
    assert len(toolchain.wrappers) == 2
    assert "Source == INSTANCE Protocol" in toolchain.wrappers[0]
    assert "Source == INSTANCE Solution" in toolchain.wrappers[1]


def test_cli_exposes_bounded_semantic_evaluator() -> None:
    args = _parser().parse_args(
        [
            "evaluate-task-semantics",
            "task/task.yaml",
            "wrapper",
            "task/semantic-contract.yaml",
            "task/upstream/Protocol.cfg",
            "--timeout-seconds",
            "45",
        ]
    )

    assert args.command == "evaluate-task-semantics"
    assert args.timeout_seconds == 45
