from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
import yaml

from tla_agent_bench.tla.behavior import (
    _cache_constant_definitions,
    ModuleNames,
    ModuleScopedOperatorOverride,
    ObservableBehaviorContract,
    _classify_tlc,
    _copy_behavior_modules,
    _extract_full_graph,
    _module_state_variables,
    _trace_inclusion_verdict,
    evaluate_task_behavior,
    extract_config_model_values,
    derive_symbolic_constant_bindings,
    extract_config_self_assignments,
    extract_constant_config,
    extract_nullary_operator_overrides,
    render_graph_config,
    render_graph_wrapper,
    render_refinement_wrapper,
    render_behavior_config,
    render_source_candidate,
    rewrite_source_as_candidate,
    validate_nullary_operator_overrides,
)
from tla_dataset_curator.cli import _parser
from tla_agent_bench.models import ProcessResult
from tla_toolkit.semantics import Definition, Module, SemanticsUnavailable, read_module


def _contract() -> ObservableBehaviorContract:
    return ObservableBehaviorContract(
        source_module="Protocol",
        constants=["Node"],
        variables=["messages", "state"],
        source_state_constraint="Bounded",
    )


def test_behavior_modules_allow_only_an_identical_public_dependency(
    tmp_path: Path,
) -> None:
    source = tmp_path / "source"
    wrapper = tmp_path / "wrapper"
    work = tmp_path / "work"
    changed_work = tmp_path / "changed-work"
    source.mkdir()
    wrapper.mkdir()
    work.mkdir()
    changed_work.mkdir()
    (source / "Protocol.tla").write_text("source", encoding="utf-8")
    (source / "Json.tla").write_text("dependency", encoding="utf-8")
    (wrapper / "Solution.tla").write_text("candidate", encoding="utf-8")
    (wrapper / "Json.tla").write_text("dependency", encoding="utf-8")
    source_modules = [
        (source / "Protocol.tla", "Protocol.tla"),
        (source / "Json.tla", "external/Json.tla"),
    ]
    wrapper_modules = [
        (wrapper / "Solution.tla", "Solution.tla"),
        (wrapper / "Json.tla", "Json.tla"),
    ]

    copied = _copy_behavior_modules(source_modules, wrapper_modules, work)

    assert set(copied) == {"Json.tla", "Protocol.tla", "Solution.tla"}
    assert (work / "Json.tla").read_text(encoding="utf-8") == "dependency"

    (wrapper / "Json.tla").write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="ambiguous module filename"):
        _copy_behavior_modules(source_modules, wrapper_modules, changed_work)


def test_contract_accepts_numeric_prefix_tla_module_name() -> None:
    contract = ObservableBehaviorContract(
        source_module="2PCwithBTM",
        variables=["state"],
    )

    assert contract.source_module == "2PCwithBTM"


def test_contract_rejects_pure_numeric_module_name() -> None:
    with pytest.raises(ValueError):
        ObservableBehaviorContract(source_module="123", variables=["state"])


def test_contract_requires_a_complete_source_variable_alias_map() -> None:
    with pytest.raises(
        ValueError, match="must map onto every declared candidate variable"
    ):
        ObservableBehaviorContract(
            source_module="Protocol",
            variables=["V1", "V2"],
            source_variables={"state": "V1"},
        )


def test_refinement_wrapper_maps_private_source_variables_to_public_aliases() -> None:
    contract = ObservableBehaviorContract(
        source_module="Protocol",
        variables=["V1"],
        source_variables={"state": "V1"},
    )

    wrapper = render_refinement_wrapper(
        module_name="Check",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )

    assert "state <- V1" in wrapper
    assert "V1 <- V1" in wrapper


def test_source_candidate_uses_private_paths_and_public_state_aliases() -> None:
    contract = ObservableBehaviorContract(
        source_module="Protocol",
        variables=["V1"],
        source_variables={"state": "V1"},
        source_init_operator_path=["Machine", "Start"],
        source_next_operator_path=["Machine", "Step"],
        source_state_constraints=["Bounded"],
    )

    candidate = render_source_candidate(contract)

    assert "state <- V1" in candidate
    assert "Init == Source!Machine!Start /\\ Source!Bounded" in candidate
    assert "Next == Source!Machine!Step /\\ (Source!Bounded)'" in candidate


def test_source_rewrite_keeps_record_labels_and_field_access() -> None:
    """A record label is not a variable.

    `[value |-> value]` names a field on the left and reads a variable on the
    right, and `record.value` reads a field. Renaming either one changes the
    shape of the record, so the source-derived control stopped agreeing with
    the source it came from.
    """

    contract = ObservableBehaviorContract(
        source_module="Protocol",
        variables=["V1"],
        source_variables={"value": "V1"},
    )

    candidate = rewrite_source_as_candidate(
        """---- MODULE Protocol ----
VARIABLE value
Init == value = [tag |-> "a", value |-> 0]
Next == value' = [value EXCEPT !.value = value.value + 1]
====
""",
        contract,
    )

    assert "VARIABLE V1" in candidate
    assert 'Init == V1 = [tag |-> "a", value |-> 0]' in candidate
    assert "V1' = [V1 EXCEPT !.value = V1.value + 1]" in candidate
    assert "V1 |->" not in candidate


def test_source_rewrite_copies_an_extended_variable_module() -> None:
    """A root that extends the module with the variables gets that module.

    The rewriter renames only the root text. A model root often extends the
    protocol module, so the control must hold the protocol text to rename it.
    A comment with one quote must not hide the code after it.
    """

    contract = ObservableBehaviorContract(
        source_module="MC",
        variables=["V1"],
        source_variables={"state": "V1"},
    )
    protocol = """---- MODULE Protocol ----
EXTENDS Naturals
VARIABLE state
\\* the "state
Init == state = 0
Next == state' = state + 1
Spec == Init /\\ [][Next]_state /\\ WF_state(Next)
Range == [x \\in DOMAIN state |-> 1..state]
====
"""

    candidate = rewrite_source_as_candidate(
        "---- MODULE MC ----\nEXTENDS Protocol, TLC\nBound == state < 3\n====\n",
        contract,
        inherited_modules=[protocol],
    )

    assert "EXTENDS Naturals, TLC" in candidate
    assert "Protocol" not in candidate
    assert "Next == V1' = V1 + 1" in candidate
    assert "[][Next]_V1 /\\ WF_V1(Next)" in candidate
    assert "[x \\in DOMAIN V1 |-> 1..V1]" in candidate
    assert candidate.index("Init ==") < candidate.index("Bound == V1 < 3")


def test_source_rewrite_changes_module_state_and_behavior_entry_point() -> None:
    contract = ObservableBehaviorContract(
        source_module="Protocol",
        variables=["V1"],
        source_variables={"state": "V1"},
        source_actions={"Step": "A1"},
        source_operators={"TypeOK": "O1"},
        source_init_operator_path=["Start"],
    )

    candidate = rewrite_source_as_candidate(
        """---- MODULE Protocol ----
VARIABLE state
Start == state = "state"
Step(value) == state' = value
Next == Step(1)
TypeOK == state \\in Nat
====
""",
        contract,
    )

    assert "---- MODULE Solution ----" in candidate
    assert "VARIABLE V1" in candidate
    assert 'Start == V1 = "state"' in candidate
    assert "Init == Start" in candidate
    assert "A1(p1) == Step(p1)" in candidate
    assert "O1 == TypeOK" in candidate
    assert candidate.index("Init == Start") < candidate.rindex("====")


def test_extract_constant_config_drops_upstream_verdict_directives() -> None:
    original = """\
CONSTANTS
  Node = {n1, n2}
  Nil = Nil
Init <- ModelInit

SPECIFICATION SourceSpec
INVARIANT SourceSafety
PROPERTY SourceLiveness
CONSTRAINT Bounded
"""

    extracted = extract_constant_config(original)
    rendered = render_behavior_config(original, state_constraint="Bounded")

    assert "Node = {n1, n2}" in extracted
    assert "Init <- ModelInit" in extracted
    assert "SPECIFICATION SourceSpec" not in extracted
    assert "SourceSafety" not in rendered
    assert "SourceLiveness" not in rendered
    assert "SPECIFICATION Spec" in rendered
    assert "INVARIANT BehaviorAgreement" in rendered
    assert "CONSTRAINT BehaviorStateConstraint" in rendered


def test_extract_config_model_values_excludes_module_constants() -> None:
    config = """CONSTANTS
Node = Node
n1 = n1
n2 = n2
Nodes = {n1, n2}
"""

    assert extract_config_model_values(
        config,
        declared_constants=["Nodes"],
        declared_operators=["Node"],
    ) == {"n1": "n1", "n2": "n2"}
    assert extract_config_self_assignments(config) == {
        "Node": "Node",
        "n1": "n1",
        "n2": "n2",
    }


def test_extract_nullary_operator_overrides_keeps_assigned_values() -> None:
    config = '''CONSTANTS
NoCPU = null
None = "none"
Node = Node
'''

    assert extract_nullary_operator_overrides(
        config,
        declared_operators=["NoCPU", "None"],
    ) == {"NoCPU": "null", "None": '"none"'}


def _write_module(path: Path, name: str, body: str) -> Path:
    path.write_text(f"---- MODULE {name} ----\n{body}\n====\n", encoding="utf-8")
    return path


def test_state_variables_include_transitive_extends_and_plain_instance(
    tmp_path: Path,
) -> None:
    history = _write_module(
        tmp_path / "History.tla", "History", "VARIABLE history"
    )
    # A plain INSTANCE substitutes by name, so the instantiating module has to
    # declare the variable that the instantiated module declares.
    ledger = _write_module(
        tmp_path / "Ledger.tla",
        "Ledger",
        "VARIABLE ledger, auxiliary, history\nINSTANCE History",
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
    dep2 = _write_module(second / "Dep.tla", "Dep", "VARIABLE other")
    root = _write_module(tmp_path / "Root.tla", "Root", "EXTENDS Dep")

    with pytest.raises(ValueError, match="ambiguous reachable module Dep"):
        _module_state_variables(root, ["state"], available_modules=[dep1, dep2])


def test_state_variable_closure_accepts_identical_reachable_module(
    tmp_path: Path,
) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    dep1 = _write_module(first / "Dep.tla", "Dep", "VARIABLE state")
    dep2 = _write_module(second / "Dep.tla", "Dep", "VARIABLE state")
    root = _write_module(tmp_path / "Root.tla", "Root", "EXTENDS Dep")

    assert _module_state_variables(
        root,
        ["state"],
        available_modules=[dep1, dep2],
    ) == ["state"]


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


def test_two_modules_declaring_one_name_report_one_variable(
    tmp_path: Path,
) -> None:
    """SANY decides what the composed specification declares.

    A reader that counted declarations in module text called this an ambiguity
    and refused it. The language merges the two declarations into one state
    variable, so the resolver reports one.
    """

    left = _write_module(tmp_path / "Left.tla", "Left", "VARIABLE state")
    right = _write_module(tmp_path / "Right.tla", "Right", "VARIABLE state")
    root = _write_module(tmp_path / "Root.tla", "Root", "EXTENDS Left, Right")

    assert _module_state_variables(
        root, ["state"], available_modules=[left, right]
    ) == ["state"]


def test_wrapper_checks_initial_and_step_inclusion_without_text_similarity() -> None:
    wrapper = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module="Protocol",
        target_module="Solution",
        contract=_contract(),
    )

    assert "Source == INSTANCE Protocol" in wrapper
    assert "Target == INSTANCE Solution" in wrapper
    assert "behaviorViolation = ~Target!Init" in wrapper
    assert "behaviorViolation' = (behaviorViolation \\/ ~" in wrapper
    assert "Source!Next \\/ UNCHANGED observableVars" in wrapper
    assert "Target!Next \\/ UNCHANGED observableVars" in wrapper
    assert "BehaviorAgreement == ~behaviorViolation" in wrapper
    assert "BehaviorStateConstraint == Source!Bounded" in wrapper
    assert "Node <- Node" in wrapper
    assert "messages <- messages" in wrapper


def test_graph_wrapper_binds_auxiliary_state_without_sharing_it() -> None:
    contract = ObservableBehaviorContract(
        source_module="Protocol",
        wrapper_module="Solution",
        constants=["Node"],
        variables=["state"],
    )
    wrapper = render_graph_wrapper(
        module_name="BehaviorWrapperGraph",
        protocol_module="Solution",
        state_variables=["history", "state"],
        contract=contract,
    )
    config = render_graph_config(
        "CONSTANT Node = n1\nSPECIFICATION WrapperSpec\n",
        contract=contract,
        protocol_module="Solution",
    )
    assert "VARIABLES history, state" in wrapper
    assert "Model == INSTANCE Solution" in wrapper
    assert "history <- history" in wrapper
    assert "state <- state" in wrapper
    assert "GraphInit == Model!Init" in wrapper
    assert "GraphNext == Model!Next" in wrapper
    assert "SPECIFICATION" not in config
    assert "INVARIANT BehaviorAgreement" not in config
    assert "INIT GraphInit" in config
    assert "NEXT GraphNext" in config


def test_graph_wrapper_maps_source_state_to_public_aliases() -> None:
    contract = ObservableBehaviorContract(
        source_module="Protocol",
        wrapper_module="Solution",
        variables=["V1"],
        source_variables={"state": "V1"},
    )

    wrapper = render_graph_wrapper(
        module_name="BehaviorSourceGraph",
        protocol_module="Protocol",
        state_variables=["state"],
        contract=contract,
    )

    assert "VARIABLES V1" in wrapper
    assert "state <- V1" in wrapper
    assert "graphVars == <<V1>>" in wrapper


def test_full_graph_extraction_forwards_the_declared_workers(
    tmp_path: Path,
) -> None:
    class GraphToolchain:
        def __init__(self) -> None:
            self.workers: list[int] = []

        def sany(
            self, module: str, cwd: Path, timeout: int = 60
        ) -> ProcessResult:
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
            **options: object,
        ) -> ProcessResult:
            self.workers.append(workers)
            graph_name = options["dump_graph"]
            assert isinstance(graph_name, str)
            (cwd / graph_name).write_text(
                'digraph {\n0 [label="state = 0", style=filled];\n}\n',
                encoding="utf-8",
            )
            return ProcessResult(
                command=["tlc", module],
                exit_code=0,
                duration_seconds=0.01,
                distinct_states=1,
            )

    toolchain = GraphToolchain()
    graph, result = _extract_full_graph(
        toolchain=toolchain,
        work=tmp_path,
        module_name="BehaviorGraph",
        protocol_module="Protocol",
        state_variables=["state"],
        contract=ObservableBehaviorContract(
            source_module="Protocol",
            variables=["state"],
        ),
        finite_config="",
        timeout_seconds=20,
        workers=7,
    )

    assert graph is not None
    assert result["verdict"] == "pass"
    assert toolchain.workers == [7]


def test_full_graph_timeout_is_a_resource_limit(tmp_path: Path) -> None:
    class TimeoutToolchain:
        def sany(
            self, module: str, cwd: Path, timeout: int = 60
        ) -> ProcessResult:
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
            **options: object,
        ) -> ProcessResult:
            return ProcessResult(
                command=["tlc", module],
                exit_code=None,
                duration_seconds=float(timeout),
                timed_out=True,
            )

    graph, result = _extract_full_graph(
        toolchain=TimeoutToolchain(),
        work=tmp_path,
        module_name="BehaviorGraph",
        protocol_module="Protocol",
        state_variables=["state"],
        contract=ObservableBehaviorContract(
            source_module="Protocol",
            variables=["state"],
        ),
        finite_config="",
        timeout_seconds=20,
        workers=1,
    )

    assert graph is None
    assert result["verdict"] == "resource_limit"
    assert result["resource_limit"] == "timeout_seconds"


def test_full_graph_size_limit_is_a_resource_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class LargeGraphToolchain:
        def sany(
            self, module: str, cwd: Path, timeout: int = 60
        ) -> ProcessResult:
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
            **options: object,
        ) -> ProcessResult:
            graph_name = options["dump_graph"]
            assert isinstance(graph_name, str)
            (cwd / graph_name).write_text("large", encoding="utf-8")
            return ProcessResult(
                command=["tlc", module],
                exit_code=0,
                duration_seconds=0.01,
                distinct_states=1,
            )

    monkeypatch.setattr("tla_agent_bench.tla.behavior._MAX_GRAPH_BYTES", 4)
    graph, result = _extract_full_graph(
        toolchain=LargeGraphToolchain(),
        work=tmp_path,
        module_name="BehaviorGraph",
        protocol_module="Protocol",
        state_variables=["state"],
        contract=ObservableBehaviorContract(
            source_module="Protocol",
            variables=["state"],
        ),
        finite_config="",
        timeout_seconds=20,
        workers=1,
    )

    assert graph is None
    assert result["verdict"] == "resource_limit"
    assert result["resource_limit"] == "max_graph_bytes"


def test_trace_inclusion_resource_limit_has_a_scored_verdict() -> None:
    assert (
        _trace_inclusion_verdict(
            {
                "complete": False,
                "included": None,
                "resource_limit": "max_product_states",
            }
        )
        == "resource_limit"
    )
    assert (
        _trace_inclusion_verdict({"complete": False, "included": None})
        == "infrastructure_error"
    )


def test_wrapper_preserves_parameterized_constant_signatures() -> None:
    contract = ObservableBehaviorContract(
        source_module="Protocol",
        constants=["Node", "Lookup", "Combine"],
        parameterized_constant_arities={"Lookup": 1, "Combine": 2},
        variables=["state"],
    )

    wrapper = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )
    config = render_behavior_config(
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
        render_behavior_config(
            config,
            declared_constants=["Lookup"],
            parameterized_constant_arities={"Lookup": 1},
        )


def test_parameterized_constant_signatures_must_match_declared_constants() -> None:
    with pytest.raises(ValueError, match="must name declared constants"):
        ObservableBehaviorContract(
            source_module="Protocol",
            constants=["Node"],
            parameterized_constant_arities={"Lookup": 1},
            variables=["state"],
        )

    for invalid_arity in (0, -1, True, "1"):
        with pytest.raises(ValueError):
            ObservableBehaviorContract(
                source_module="Protocol",
                constants=["Lookup"],
                parameterized_constant_arities={"Lookup": invalid_arity},
                variables=["state"],
            )


def test_wrapper_can_use_a_shared_evaluator_scope_module() -> None:
    contract = ObservableBehaviorContract(
        source_module="Protocol",
        constants=["Node"],
        variables=["state"],
        shared_scope_module="FiniteScope",
        shared_scope_state_constraint="StateConstraint",
    )

    wrapper = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )

    assert "INSTANCE FiniteScope" in wrapper
    assert "Node <- Node" in wrapper
    assert "state <- state" in wrapper
    assert "BehaviorStateConstraint == StateConstraint" in wrapper
    assert "Source!StateConstraint" not in wrapper


def test_adapter_propagates_audited_nullary_operator_overrides() -> None:
    contract = ObservableBehaviorContract(
        source_module="Protocol",
        constants=["Node"],
        variables=["state"],
        nullary_operator_overrides={
            "Faded": "FiniteFaded",
            "Empty": "FiniteEmpty",
        },
    )

    wrapper = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )
    config = render_behavior_config(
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
        "CONSTANTS Node, BehaviorOverride_Faded, BehaviorOverride_Empty"
        in wrapper
    )
    assert "Faded <- Faded" not in wrapper
    assert "Empty <- Empty" not in wrapper
    assert "BehaviorOverride_Faded = FiniteFaded" in config
    assert "BehaviorOverride_Empty = FiniteEmpty" in config
    assert (
        "Faded <- [Protocol] BehaviorOverride_Faded"
        in config
    )
    assert (
        "Faded <- [Solution] BehaviorOverride_Faded"
        in config
    )
    assert "Empty <- [Protocol] BehaviorOverride_Empty" in config
    assert "Empty <- [Solution] BehaviorOverride_Empty" in config


def test_contract_accepts_literal_nullary_operator_override_value() -> None:
    contract = ObservableBehaviorContract(
        source_module="Protocol",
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
        ObservableBehaviorContract(
            source_module="Protocol",
            variables=["state"],
            nullary_operator_overrides={"None": value},
        )


def test_nullary_override_binds_a_declared_constant_by_substitution() -> None:
    """One model value reaches a definition and a constant declaration.

    The source defines the name, so TLC overrides the definition in that
    module. The candidate declares the same name as a CONSTANT, so the wrapper
    substitutes the binding in the INSTANCE. TLC refuses an override for a name
    that a module does not define, so the configuration must not name that
    module.
    """

    contract = ObservableBehaviorContract(
        source_module="Protocol",
        constants=["Node"],
        variables=["state"],
        nullary_operator_overrides={"NoNode": "NoNode"},
    )
    module_names = {
        "Protocol": ModuleNames(
            constants=frozenset({"Node"}),
            nullary_definitions=frozenset({"NoNode"}),
        ),
        "Solution": ModuleNames(constants=frozenset({"Node", "NoNode"})),
    }
    wrapper = render_refinement_wrapper(
        module_name="Check",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
        module_names=module_names,
    )
    rendered = render_behavior_config(
        "CONSTANTS\n  Node = {n1}\n  NoNode = NoNode\n",
        nullary_operator_overrides={"NoNode": "NoNode"},
        declared_constants=["Node"],
        instantiated_modules=("Protocol", "Solution"),
        module_names=module_names,
    )

    assert "CONSTANTS Node, BehaviorOverride_NoNode" in wrapper
    assert (
        "Target == INSTANCE Solution\n"
        "    WITH Node <- Node,\n"
        "        state <- state,\n"
        "        NoNode <- BehaviorOverride_NoNode" in wrapper
    )
    assert "INSTANCE Protocol\n    WITH Node <- Node,\n        state <- state\n" in wrapper
    assert "BehaviorOverride_NoNode = NoNode" in rendered
    assert "NoNode <- [Protocol] BehaviorOverride_NoNode" in rendered
    assert "[Solution]" not in rendered


def test_nullary_override_still_reaches_every_module_without_semantics() -> None:
    rendered = render_behavior_config(
        "CONSTANTS\n  Node = {n1}\n  NoNode = NoNode\n",
        nullary_operator_overrides={"NoNode": "NoNode"},
        declared_constants=["Node"],
        instantiated_modules=("Protocol", "Solution"),
    )

    assert "NoNode <- [Protocol] BehaviorOverride_NoNode" in rendered
    assert "NoNode <- [Solution] BehaviorOverride_NoNode" in rendered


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
    rendered = render_behavior_config(
        original,
        module_scoped_operator_overrides={"Epochs": override},
        declared_constants=["Node"],
    )

    assert "Epochs = [ProtocolCore]{0, 1, 2}" in rendered
    assert "BehaviorOverride_Epochs" not in rendered


def test_module_scoped_operator_override_fails_on_rhs_change() -> None:
    override = ModuleScopedOperatorOverride(
        module="ProtocolCore",
        expression="{0, 1, 2}",
    )
    with pytest.raises(ValueError, match="must equal"):
        render_behavior_config(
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
    rendered = render_behavior_config(
        config,
        config_model_values={"n1": "n1"},
        declared_constants=["Node"],
    )
    assert "n1 = n1" in rendered

    with pytest.raises(ValueError, match="must equal n1"):
        render_behavior_config(
            "CONSTANTS\n  Node = n1\n  n1 = n2",
            config_model_values={"n1": "n1"},
            declared_constants=["Node"],
        )


def test_wrapper_renders_only_explicit_audited_config_operator_scope() -> None:
    contract = ObservableBehaviorContract(
        source_module="Protocol",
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
        module_name="BehaviorUpstreamToWrapper",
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
    contract = ObservableBehaviorContract(
        source_module="Protocol",
        constants=["Principal", "Lookup"],
        parameterized_constant_arities={"Lookup": 1},
        variables=["state"],
        config_scope_operators={
            "FiniteLookup": "[owner |-> Principal, key |-> item]"
        },
        config_scope_operator_parameters={"FiniteLookup": ["item"]},
    )
    wrapper = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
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


def test_behavior_config_qualifies_exported_operator_substitutions() -> None:
    rendered = render_behavior_config(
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


STATE_MODULE = """---- MODULE States ----
CONSTANT Node
VARIABLE state

Ready == {n \\in Node : state[n] = "ready"}
====
"""

NESTED_INSTANCE_SOURCE = """---- MODULE Protocol ----
CONSTANT Node
VARIABLE state

INSTANCE States

Init == state = [n \\in Node |-> "ready"]

Next == state' = [n \\in Node |-> "done"]
====
"""


def _nested_instance_contract() -> ObservableBehaviorContract:
    return ObservableBehaviorContract(
        source_module="Protocol",
        constants=["Node"],
        variables=["V1"],
        source_variables={"state": "V1"},
        source_operators={"Ready": "O1"},
    )


def test_source_rewrite_substitutes_a_nested_variable_declaring_instance() -> None:
    """A renamed variable must reach the module the source instantiates.

    The source writes a bare `INSTANCE States`, so TLA+ substitutes every
    declaration by its own name. Renaming `state` to `V1` takes that name away
    and leaves the instantiated `state` with no substitution, which SANY
    rejects. The rewrite must state the substitution the source left implicit.
    """

    candidate = rewrite_source_as_candidate(
        NESTED_INSTANCE_SOURCE,
        _nested_instance_contract(),
        inherited_modules=[STATE_MODULE],
    )

    assert "INSTANCE States WITH state <- V1" in candidate
    assert "VARIABLE V1" in candidate
    # `Ready` comes from the instantiated module, so the arity reader must
    # reach it to publish the contract alias.
    assert "O1 == Ready" in candidate


def test_source_rewrite_leaves_an_unrelated_instance_alone() -> None:
    """A module that declares no renamed name keeps the source instance."""

    helpers = """---- MODULE Helpers ----
CONSTANT Node

Peers(n) == Node \\ {n}
====
"""
    source = NESTED_INSTANCE_SOURCE.replace(
        "INSTANCE States", "INSTANCE Helpers"
    )

    candidate = rewrite_source_as_candidate(
        source,
        _nested_instance_contract().model_copy(
            update={"source_operators": {"Peers": "O1"}}
        ),
        inherited_modules=[helpers],
    )

    assert "INSTANCE Helpers\n" in candidate
    assert "WITH" not in candidate
    assert "O1(p1) == Peers(p1)" in candidate


def test_source_rewrite_keeps_the_left_side_of_a_stated_substitution() -> None:
    """The left side of a WITH item names the instantiated module.

    The rename must not reach it, because the instantiated module still
    declares `state`. The right side is an expression of the enclosing module,
    so the rename must reach that.
    """

    source = NESTED_INSTANCE_SOURCE.replace(
        "INSTANCE States", "INSTANCE States WITH state <- state"
    )

    candidate = rewrite_source_as_candidate(
        source,
        _nested_instance_contract(),
        inherited_modules=[STATE_MODULE],
    )

    assert "INSTANCE States WITH state <- V1" in candidate
    assert candidate.count("INSTANCE States") == 1


def test_source_rewrite_completes_a_partial_substitution_through_extends() -> None:
    """An instance must substitute what the module inherits through EXTENDS.

    The source states one substitution and leaves the second implicit. The
    instantiated module inherits both declarations, so the rewrite must add the
    one the source left out and keep the one the source stated.
    """

    base = """---- MODULE Base ----
CONSTANT Node
VARIABLES state, pending
====
"""
    theorems = """---- MODULE Theorems ----
EXTENDS Base

Safe == pending = {}
====
"""
    source = """---- MODULE Protocol ----
CONSTANT Node
VARIABLES state, pending

Mirror == state

Model == INSTANCE Theorems WITH state <- Mirror

Init == state = "ready" /\\ pending = {}

Next == UNCHANGED <<state, pending>>
====
"""
    contract = ObservableBehaviorContract(
        source_module="Protocol",
        constants=["Node"],
        variables=["V1", "V2"],
        source_variables={"state": "V1", "pending": "V2"},
    )

    candidate = rewrite_source_as_candidate(
        source, contract, inherited_modules=[base, theorems]
    )

    assert (
        "Model == INSTANCE Theorems WITH pending <- V2, state <- Mirror"
        in candidate
    )


def test_source_rewrite_ignores_an_instance_inside_a_comment() -> None:
    source = NESTED_INSTANCE_SOURCE.replace(
        "INSTANCE States", "\\* INSTANCE States\nINSTANCE States"
    )

    candidate = rewrite_source_as_candidate(
        source,
        _nested_instance_contract(),
        inherited_modules=[STATE_MODULE],
    )

    assert "\\* INSTANCE States\n" in candidate
    assert candidate.count("INSTANCE States WITH state <- V1") == 1


def _exported_operator_contract() -> ObservableBehaviorContract:
    return ObservableBehaviorContract(
        source_module="Protocol",
        constants=["Node"],
        variables=["V1"],
        config_scope_extends=["FiniteSets"],
        config_scope_exported_operators=["IsFiniteSet"],
        exported_operator_substitutions={"IsDenumerableSet": "IsFiniteSet"},
    )


EXPORTED_OPERATOR_CONFIG = """CONSTANTS
  Node = {n1, n2}
  IsDenumerableSet <- IsFiniteSet
"""


def test_exported_operator_binds_a_declared_constant_by_substitution() -> None:
    """An exported operator substitution reaches a constant declaration too.

    The source defines `IsDenumerableSet` with one parameter, so TLC overrides
    that definition in the source module. The candidate declares the same name
    as a CONSTANT, so the wrapper substitutes the binding in the INSTANCE. TLC
    refuses an override for a name that a module does not define, so the
    configuration must not name the candidate module.
    """

    contract = _exported_operator_contract()
    module_names = {
        "Protocol": ModuleNames(
            constants=frozenset({"Node"}),
            definitions=frozenset({"IsDenumerableSet"}),
        ),
        "Solution": ModuleNames(
            constants=frozenset({"Node", "IsDenumerableSet"})
        ),
    }
    wrapper = render_refinement_wrapper(
        module_name="Check",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
        module_names=module_names,
    )
    rendered = render_behavior_config(
        EXPORTED_OPERATOR_CONFIG,
        declared_constants=["Node"],
        instantiated_modules=["Protocol", "Solution"],
        exported_operator_substitutions=contract.exported_operator_substitutions,
        module_names=module_names,
    )

    assert "Target == INSTANCE Solution" in wrapper
    assert "IsDenumerableSet <- IsFiniteSet" in wrapper
    assert "Source == INSTANCE Protocol" in wrapper
    assert "IsDenumerableSet <- [Protocol] IsFiniteSet" in rendered
    assert "[Solution]" not in rendered


def test_exported_operator_keeps_every_override_a_module_defines() -> None:
    """A candidate that defines the name still needs the config override."""

    contract = _exported_operator_contract()
    module_names = {
        "Protocol": ModuleNames(
            constants=frozenset({"Node"}),
            definitions=frozenset({"IsDenumerableSet"}),
        ),
        "Solution": ModuleNames(
            constants=frozenset({"Node"}),
            definitions=frozenset({"IsDenumerableSet"}),
        ),
    }
    wrapper = render_refinement_wrapper(
        module_name="Check",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
        module_names=module_names,
    )
    rendered = render_behavior_config(
        EXPORTED_OPERATOR_CONFIG,
        declared_constants=["Node"],
        instantiated_modules=["Protocol", "Solution"],
        exported_operator_substitutions=contract.exported_operator_substitutions,
        module_names=module_names,
    )

    assert "IsDenumerableSet <-" not in wrapper
    assert "IsDenumerableSet <- [Protocol] IsFiniteSet" in rendered
    assert "IsDenumerableSet <- [Solution] IsFiniteSet" in rendered


def test_exported_operator_uses_source_arity() -> None:
    """Keep same-arity overrides and skip a private candidate collision."""

    source = ("IsDenumerableSet", "Sets", 1)

    def render(solution: tuple[str, str, int]) -> str:
        return render_behavior_config(
            EXPORTED_OPERATOR_CONFIG,
            declared_constants=["Node"],
            instantiated_modules=["Protocol", "Solution"],
            exported_operator_substitutions={"IsDenumerableSet": "IsFiniteSet"},
            exported_operator_reference_module="Protocol",
            module_names={
                module: ModuleNames(
                    definitions=frozenset({"IsDenumerableSet"}),
                    definition_identities=frozenset({identity}),
                )
                for module, identity in (
                    ("Protocol", source),
                    ("Solution", solution),
                )
            },
        )

    private = render(("IsDenumerableSet", "Solution", 0))
    inherited = render(source)
    own = render(("IsDenumerableSet", "Solution", 1))

    assert "IsDenumerableSet <- [Protocol] IsFiniteSet" in private
    assert "[Solution]" not in private
    assert "IsDenumerableSet <- [Solution] IsFiniteSet" in inherited
    assert "IsDenumerableSet <- [Solution] IsFiniteSet" in own


def test_exported_operator_override_goes_away_when_no_module_defines_it() -> None:
    """The graph path instantiates one module. It may bind the whole name."""

    contract = _exported_operator_contract()
    rendered = render_behavior_config(
        EXPORTED_OPERATOR_CONFIG,
        declared_constants=["Node"],
        instantiated_modules=["Solution"],
        exported_operator_substitutions=contract.exported_operator_substitutions,
        module_names={
            "Solution": ModuleNames(
                constants=frozenset({"Node", "IsDenumerableSet"})
            )
        },
    )

    assert "IsDenumerableSet" not in rendered
    assert "Node = {n1, n2}" in rendered


def test_exported_operator_reaches_every_module_without_semantics() -> None:
    """Without a semantic reading the config keeps its earlier shape."""

    contract = _exported_operator_contract()
    rendered = render_behavior_config(
        EXPORTED_OPERATOR_CONFIG,
        declared_constants=["Node"],
        instantiated_modules=["Protocol", "Solution"],
        exported_operator_substitutions=contract.exported_operator_substitutions,
    )

    assert "IsDenumerableSet <- [Protocol] IsFiniteSet" in rendered
    assert "IsDenumerableSet <- [Solution] IsFiniteSet" in rendered


def test_behavior_config_preserves_separate_named_instance_assignment() -> None:
    rendered = render_behavior_config(
        """CONSTANTS
  Ballot <- MCBallot
  Ballot <-[Voting] MCBallot
        """,
        instantiated_modules=["Protocol", "Solution"],
        exported_constant_substitutions={"Ballot": "MCBallot"},
    )

    assert "Ballot <- MCBallot\n" not in rendered
    assert "Ballot <-[Voting] MCBallot" in rendered

    contract = ObservableBehaviorContract(
        source_module="Protocol",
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
    contract = ObservableBehaviorContract(
        source_module="Protocol",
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
    contract = ObservableBehaviorContract(
        source_module="Protocol",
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
        ObservableBehaviorContract(
            source_module="Protocol",
            constants=["Network"],
            variables=["state"],
            config_scope_exported_operators=["SmallNetwork"],
            config_scope_substitutions={"Network": "SmallNetwork"},
        )


def test_source_absent_config_rhs_is_declared_as_an_exact_model_value() -> None:
    contract = ObservableBehaviorContract(
        source_module="Protocol",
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
    rendered = render_behavior_config(
        "CONSTANT Root <- RootVal",
        declared_constants=["Root"],
        config_model_value_substitutions={"Root": "RootVal"},
    )

    assert "CONSTANTS Root, RootVal" in wrapper
    assert "Root <- RootVal" in rendered
    assert "RootVal = RootVal" in rendered
    with pytest.raises(ValueError, match="exactly once with '<-'"):
        render_behavior_config(
            "CONSTANT Root <- Wrong",
            config_model_value_substitutions={"Root": "RootVal"},
        )


def test_source_defined_config_rhs_uses_audited_wrapper_scope_operator() -> None:
    contract = ObservableBehaviorContract(
        source_module="Protocol",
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
    rendered = render_behavior_config(
        "CONSTANT Offers <- OffersVal",
        declared_constants=["Offers"],
        config_scope_substitutions={"Offers": "OffersVal"},
    )

    assert "OffersVal == {{a}, {b}}" in wrapper
    assert "Offers <- OffersVal" in rendered
    with pytest.raises(ValueError, match="must name audited scope operators"):
        ObservableBehaviorContract(
            source_module="Protocol",
            constants=["Offers"],
            variables=["state"],
            config_scope_substitutions={"Offers": "Missing"},
        )


def test_exported_operator_substitutions_reports_explicit_error() -> None:
    with pytest.raises(
        ValueError,
        match="targets must name audited config scope operators or exported operators",
    ):
        ObservableBehaviorContract(
            source_module="Protocol",
            variables=["state"],
            exported_operator_substitutions={"Nat": "MCNat"},
        )
    with pytest.raises(ValueError, match="unsafe or reserved"):
        ObservableBehaviorContract(
            source_module="Protocol",
            variables=["state"],
            config_scope_operators={"MCNat": "0 .. 3"},
            exported_operator_substitutions={"Init": "MCNat"},
        )

    contract = ObservableBehaviorContract(
        source_module="Protocol",
        variables=["state"],
        config_scope_operators={"MCNat": "0 .. 3"},
        exported_operator_substitutions={"Nat": "MCNat"},
    )
    assert contract.exported_operator_substitutions == {"Nat": "MCNat"}

    standard_export_contract = ObservableBehaviorContract(
        source_module="Protocol",
        variables=["state"],
        config_scope_extends=["FiniteSets"],
        config_scope_exported_operators=["IsFiniteSet"],
        exported_operator_substitutions={
            "IsDenumerableSet": "IsFiniteSet"
        },
    )
    assert standard_export_contract.config_scope_extends == ["FiniteSets"]

    with pytest.raises(ValueError, match="exactly once with '<-'"):
        render_behavior_config(
            "CONSTANT Nat <- WrongNat",
            instantiated_modules=["Protocol", "Solution"],
            exported_operator_substitutions={"Nat": "MCNat"},
        )
    with pytest.raises(ValueError, match="instantiated_modules are required"):
        render_behavior_config(
            "CONSTANT Nat <- MCNat",
            exported_operator_substitutions={"Nat": "MCNat"},
        )


def test_parameterized_config_environment_fails_closed() -> None:
    with pytest.raises(ValueError, match="must name declared scope operators"):
        ObservableBehaviorContract(
            source_module="Protocol",
            constants=["Lookup"],
            parameterized_constant_arities={"Lookup": 1},
            variables=["state"],
            config_scope_operator_parameters={"Missing": ["item"]},
        )
    with pytest.raises(ValueError, match="nonempty unique parameters"):
        ObservableBehaviorContract(
            source_module="Protocol",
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
        ObservableBehaviorContract(
            source_module="Protocol",
            constants=["KEY"],
            variables=["state"],
            config_model_values={"k1": "k1"},
            config_scope_constants=["k1"],
            config_scope_operators={"Keys": expression},
        )


def test_contract_rejects_config_model_value_name_collisions() -> None:
    with pytest.raises(ValueError, match="must be disjoint"):
        ObservableBehaviorContract(
            source_module="Protocol",
            constants=["Node"],
            variables=["state"],
            config_model_values={"Node": "n1"},
        )


def test_operator_overrides_require_explicit_unique_instance_modules() -> None:
    with pytest.raises(ValueError, match="instantiated_modules are required"):
        render_behavior_config(
            "CONSTANT Faded = FiniteFaded",
            nullary_operator_overrides={"Faded": "FiniteFaded"},
            declared_constants=[],
        )
    with pytest.raises(ValueError, match="nonempty and unique"):
        render_behavior_config(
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
        ObservableBehaviorContract(
            source_module="Protocol",
            constants=["Node"],
            variables=["state"],
            nullary_operator_overrides={override: "FiniteValue"},
        )


def test_contract_rejects_generated_override_binding_collision() -> None:
    with pytest.raises(ValueError, match="generated.*binding collides"):
        ObservableBehaviorContract(
            source_module="Protocol",
            constants=["BehaviorOverride_Faded"],
            variables=["state"],
            nullary_operator_overrides={"Faded": "FiniteFaded"},
        )


def test_tlc_result_classification_is_honest() -> None:
    ok = ProcessResult(command=[], exit_code=0, duration_seconds=0.1)
    mismatch = ProcessResult(
        command=[],
        exit_code=12,
        duration_seconds=0.1,
        stdout="Error: Invariant BehaviorAgreement is violated.",
    )
    parse_error = ProcessResult(
        command=[],
        exit_code=1,
        duration_seconds=0.1,
        stderr="Semantic errors:",
    )
    value_mismatch = ProcessResult(
        command=[],
        exit_code=75,
        duration_seconds=0.1,
        stdout=(
            "Error: Attempted to check equality of the set {} with the "
            "value: (n1 :> FALSE)"
        ),
    )
    ordering_mismatch = ProcessResult(
        command=[],
        exit_code=75,
        duration_seconds=0.1,
        stdout=(
            "Error: Attempted to compare an integer with non-integer: k1."
        ),
    )
    equality_shape_mismatch = ProcessResult(
        command=[],
        exit_code=75,
        duration_seconds=0.1,
        stdout=(
            'Error: Attempted to check equality of the string "white" with '
            "the integer 0."
        ),
    )
    membership_mismatch = ProcessResult(
        command=[],
        exit_code=75,
        duration_seconds=0.1,
        stdout=(
            "Error: Attempted to check if the non-enumerable value "
            "(n1 :> TRUE) is element of {{}, {n1}}"
        ),
    )
    # A candidate that models an observable state as a record where the source
    # uses a tuple makes TLC stop on the first comparison. The candidate
    # disagrees with the source, so this is a behavior mismatch. Reading it as
    # an evaluator failure would take the run out of the denominator.
    shape_mismatch = ProcessResult(
        command=[],
        exit_code=75,
        duration_seconds=0.1,
        stdout=(
            "Error: Attempted to check if non-record <<\"blue\", 0>> is in "
            "the set of records: { [color |-> \"blue\", meetings |-> 0] }"
        ),
    )
    tuple_shape_mismatch = ProcessResult(
        command=[],
        exit_code=75,
        duration_seconds=0.1,
        stdout=(
            "Error: Attempted to check if non-tuple "
            "[color |-> \"blue\", meetings |-> 0] is in the set of tuples: "
            "{<<\"blue\", 0>>}"
        ),
    )
    function_shape_mismatch = ProcessResult(
        command=[],
        exit_code=75,
        duration_seconds=0.1,
        stdout=(
            "Error: Attempted to check if\n"
            "FALSE\n"
            "which is not a TLC function value, is in the set of functions "
            "from 0..3 to BOOLEAN.\n"
            "TLC was unable to fingerprint."
        ),
    )
    enumeration_mismatch = ProcessResult(
        command=[],
        exit_code=75,
        duration_seconds=0.1,
        stdout=(
            "Error: Attempted to enumerate a set of the form [D -> R], "
            "but the domain D cannot be enumerated."
        ),
    )
    undefined_candidate_identifier = ProcessResult(
        command=[],
        exit_code=75,
        duration_seconds=0.1,
        stdout=(
            "Error: In evaluation, the identifier V4 is either undefined "
            "or not an operator.\n"
            "Line 79, column 13 to line 79, column 40 in Solution"
        ),
    )
    undefined_source_identifier = undefined_candidate_identifier.model_copy(
        update={
            "stdout": undefined_candidate_identifier.stdout.replace(
                "in Solution", "in Protocol"
            )
        }
    )
    non_enumerable_candidate_bound = ProcessResult(
        command=[],
        exit_code=75,
        duration_seconds=0.1,
        stdout=(
            "TLC encountered a non-enumerable quantifier bound\nNat.\n"
            "line 14, col 40 to line 14, col 42 of module Solution"
        ),
    )
    non_enumerable_source_bound = non_enumerable_candidate_bound.model_copy(
        update={
            "stdout": non_enumerable_candidate_bound.stdout.replace(
                "module Solution", "module Protocol"
            )
        }
    )
    unrelated_fingerprint_error = ProcessResult(
        command=[],
        exit_code=75,
        duration_seconds=0.1,
        stdout="Error: TLC was unable to fingerprint.",
    )
    timeout = ProcessResult(
        command=[],
        exit_code=None,
        duration_seconds=1.0,
        timed_out=True,
    )
    heap_exhaustion = ProcessResult(
        command=[],
        exit_code=1,
        duration_seconds=0.1,
        stderr="java.lang.OutOfMemoryError: Java heap space",
    )
    graph_storage_exhaustion = ProcessResult(
        command=[],
        exit_code=1,
        duration_seconds=0.1,
        stderr="Cannot write BehaviorGraph.dot: No space left on device",
    )

    assert _classify_tlc(ok) == "pass"
    assert _classify_tlc(mismatch) == "behavior_mismatch"
    assert _classify_tlc(value_mismatch) == "behavior_mismatch"
    assert _classify_tlc(ordering_mismatch) == "behavior_mismatch"
    assert _classify_tlc(equality_shape_mismatch) == "behavior_mismatch"
    assert _classify_tlc(membership_mismatch) == "behavior_mismatch"
    assert _classify_tlc(shape_mismatch) == "behavior_mismatch"
    assert _classify_tlc(tuple_shape_mismatch) == "behavior_mismatch"
    assert _classify_tlc(function_shape_mismatch) == "behavior_mismatch"
    assert _classify_tlc(
        ok.model_copy(update={"exit_code": 75, "stdout": "The symmetry values must be function records."})
    ) == "behavior_mismatch"
    assert _classify_tlc(
        ok.model_copy(update={"exit_code": 75, "stdout": "The symmetry operator must specify a set of functions."})
    ) == "behavior_mismatch"
    assert _classify_tlc(enumeration_mismatch) == "behavior_mismatch"
    assert _classify_tlc(undefined_candidate_identifier) == "behavior_mismatch"
    assert _classify_tlc(undefined_source_identifier) == "infrastructure_error"
    assert _classify_tlc(non_enumerable_candidate_bound) == "behavior_mismatch"
    assert _classify_tlc(non_enumerable_source_bound) == "infrastructure_error"
    assert _classify_tlc(unrelated_fingerprint_error) == "infrastructure_error"
    assert _classify_tlc(parse_error) == "infrastructure_error"
    assert _classify_tlc(timeout) == "resource_limit"
    assert _classify_tlc(heap_exhaustion) == "resource_limit"
    assert _classify_tlc(graph_storage_exhaustion) == "resource_limit"


def test_contract_rejects_duplicate_or_overlapping_state_names() -> None:
    try:
        ObservableBehaviorContract(
            source_module="Protocol",
            constants=["Node"],
            variables=["Node"],
        )
    except ValueError as exc:
        assert "disjoint" in str(exc)
    else:
        raise AssertionError("overlapping constant and variable must be rejected")


def test_contract_requires_both_shared_scope_fields() -> None:
    with pytest.raises(ValueError, match="must be declared together"):
        ObservableBehaviorContract(
            source_module="Protocol",
            variables=["state"],
            shared_scope_module="FiniteScope",
        )


def test_contract_requires_one_explicit_symmetry_alias_pair() -> None:
    with pytest.raises(ValueError, match="must be declared together"):
        ObservableBehaviorContract(
            source_module="Protocol",
            variables=["state"],
            source_symmetry_operator="Perms",
        )
    with pytest.raises(ValueError, match="must match one source operator alias"):
        ObservableBehaviorContract(
            source_module="Protocol",
            variables=["state"],
            source_operators={"Perms": "PublicPerms"},
            source_symmetry_operator="Perms",
            wrapper_symmetry_operator="WrongPerms",
        )


def test_behavior_config_rejects_an_unsafe_symmetry_name() -> None:
    with pytest.raises(ValueError, match="simple identifier"):
        render_behavior_config(
            "CONSTANT Node = n1",
            symmetry_operator="Perms\\nINVARIANT Unsafe",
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
        assert "INVARIANT BehaviorAgreement" in (cwd / config).read_text(
            encoding="utf-8"
        )
        return ProcessResult(
            command=["tlc", module],
            exit_code=0,
            duration_seconds=0.02,
            states_found=4,
            distinct_states=3,
        )


def _behavior_package(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    package = tmp_path / "task"
    imported = package / "upstream/spec"
    imported.mkdir(parents=True)
    (package / "task-input").mkdir()
    (package / "hidden-eval-data").mkdir()
    source_text = b"""---- MODULE Protocol ----
CONSTANT Node
VARIABLE state
Init == state = 0
Next == state' = 1 - state
====
"""
    config = b"CONSTANT Node = n1\nSPECIFICATION SourceSpec\n"
    readme = b"Protocol description.\n"
    license_text = b"MIT\n"
    (imported / "Protocol.tla").write_bytes(source_text)
    (imported / "Protocol.cfg").write_bytes(config)
    (imported / "README.md").write_bytes(readme)
    (package / "upstream/LICENSE").write_bytes(license_text)

    def local(path: str, data: bytes) -> dict[str, str]:
        return {
            "source_path": path,
            "sha256": hashlib.sha256(data).hexdigest(),
        }

    manifest = {
        "task_id": "behavior-sample",
        "split": "unassigned",
        "category": "consensus_smr",
        "source_record": {
            "repository": "https://github.com/example/protocol",
            "commit": "0" * 40,
            "root": "spec/Protocol.tla",
            "configs": ["spec/Protocol.cfg"],
            "documents": ["spec/README.md"],
            "module_search_paths": [],
            "license": {
                "identifier": "MIT",
                "url": "https://github.com/example/protocol/blob/main/LICENSE",
                "source_path": "LICENSE",
            },
        },
        "local_files": [
            local("LICENSE", license_text),
            local("spec/Protocol.tla", source_text),
            local("spec/Protocol.cfg", config),
            local("spec/README.md", readme),
        ],
        "prompt_path": "task-input/prompt.md",
        "curator_status": "prompt_ready",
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
    ]
    (package / "task-input/prompt.md").write_text(
        "# Task\n\n"
        + "\n\n".join(
            f"## {section}\n\nBased on the source prose for {section}."
            for section in sections
        ),
        encoding="utf-8",
    )
    manifest_path = package / "hidden-eval-data/manifest.yaml"
    manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
    (package / "task-input/interface.yaml").write_text(
        "constants: [Node]\nvariables: [state]\nactions: []\n"
        "operators: [Init, Next]\n",
        encoding="utf-8",
    )
    contract_path = package / "observable-contract.yaml"
    contract_path.write_text(
        yaml.safe_dump(
            {
                "source_module": "Protocol",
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


def test_end_to_end_behavior_pass_is_not_an_official_pass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest, wrapper, contract, config = _behavior_package(tmp_path)
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"behavior test jar")
    monkeypatch.setattr(
        "tla_agent_bench.tla.probe.TLAPLUS_TOOLS_SHA256",
        hashlib.sha256(b"behavior test jar").hexdigest(),
    )
    toolchain = _FakeToolchain(jar)

    result = evaluate_task_behavior(
        manifest, wrapper, contract, config, toolchain, timeout_seconds=11
    )

    assert result["behavior_equivalence_assessed"] is True
    assert result["behavior_pass"] is True
    assert result["official_pass"] is None
    assert len(toolchain.wrappers) == 2
    assert "Source == INSTANCE Protocol" in toolchain.wrappers[0]
    assert "Source == INSTANCE Solution" in toolchain.wrappers[1]


def test_cli_exposes_bounded_behavior_evaluator() -> None:
    args = _parser().parse_args(
        [
            "check-behavior",
            "task/hidden-eval-data/manifest.yaml",
            "wrapper",
            "task/behavior-contract.yaml",
            "task/upstream/Protocol.cfg",
            "--timeout-seconds",
            "45",
        ]
    )

    assert args.command == "check-behavior"
    assert args.timeout_seconds == 45


def _symbol_contract() -> ObservableBehaviorContract:
    return ObservableBehaviorContract(
        source_module="Protocol",
        constants=["Node"],
        variables=["state"],
        source_operators={
            "UNKNOWN": "O1",
            "Quorum": "O2",
            "States": "O3",
            "TWICE": "O4",
        },
    )


def _nullary(**values: str | None) -> tuple[Definition, ...]:
    return tuple(
        Definition(
            name=name,
            arity=0,
            parameters=(),
            local=False,
            module="M",
            line=1,
            string_value=value,
        )
        for name, value in values.items()
    )


def test_symbolic_bindings_take_only_single_string_literals() -> None:
    """Numbers, sets and names with multiple definitions are not labels."""
    bindings = derive_symbolic_constant_bindings(
        _symbol_contract(),
        source_module=Module(
            name="Protocol",
            definitions=(
                *_nullary(UNKNOWN="UNKNOWN", Quorum=None, States=None, TWICE="a"),
                *_nullary(TWICE="b"),
            ),
        ),
        candidate_module=Module(
            name="Solution",
            definitions=_nullary(O1="unknown", O2="two", O3=None, O4="a"),
        ),
    )
    assert bindings == {"O1": '"UNKNOWN"'}


def test_symbolic_bindings_keep_a_candidate_meaning() -> None:
    """Swapped labels and nonliteral expressions keep their definitions."""
    contract = ObservableBehaviorContract(
        source_module="Protocol",
        variables=["state"],
        source_operators={"WHITE": "O1", "BLACK": "O2", "NONE": "O3"},
    )
    bindings = derive_symbolic_constant_bindings(
        contract,
        source_module=Module(
            name="Protocol", definitions=_nullary(WHITE="white", BLACK="black", NONE="none")
        ),
        candidate_module=Module(
            name="Solution", definitions=_nullary(O1="black", O2="white", O3=None)
        ),
    )
    assert bindings == {}


def test_symbolic_bindings_skip_an_undefined_candidate_alias() -> None:
    bindings = derive_symbolic_constant_bindings(
        _symbol_contract(),
        source_module=Module(name="Protocol", definitions=_nullary(UNKNOWN="UNKNOWN")),
        candidate_module=Module(name="Solution"),
    )
    assert bindings == {}


def test_sany_preserves_escaped_label_values(tmp_path: Path) -> None:
    source = _write_module(
        tmp_path / "Protocol.tla", "Protocol", r'UNKNOWN == "a\"b\\c"'
    )
    renamed = _write_module(
        tmp_path / "Solution.tla", "Solution", 'O1 ==\n    ("other") (* label *)'
    )
    bindings = derive_symbolic_constant_bindings(
        _symbol_contract(),
        source_module=read_module(source).root_module(),
        candidate_module=read_module(renamed).root_module(),
    )
    assert bindings == {"O1": r'"a\"b\\c"'}


def test_label_collision_includes_an_unchanged_label() -> None:
    with pytest.raises(ValueError, match="distinct source labels"):
        derive_symbolic_constant_bindings(
            _symbol_contract(),
            source_module=Module(
                name="Protocol", definitions=_nullary(UNKNOWN="a", TWICE="b")
            ),
            candidate_module=Module(name="Solution", definitions=_nullary(O1="a", O4="a")),
        )


def test_symbolic_bindings_override_only_the_defining_module() -> None:
    contract = _symbol_contract().model_copy(
        update={"symbolic_constant_bindings": {"O1": '"UNKNOWN"'}}
    )
    module_names = {
        "Protocol": ModuleNames(nullary_definitions=frozenset({"UNKNOWN"})),
        "Solution": ModuleNames(nullary_definitions=frozenset({"O1"})),
    }
    wrapper = render_refinement_wrapper(
        module_name="Check",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
        module_names=module_names,
    )
    graph = render_graph_config(
        "CONSTANTS\n  Node = {n1}\n",
        contract=contract,
        protocol_module="Solution",
        module_names=module_names,
    )

    assert 'BehaviorSymbol_O1 == "UNKNOWN"' in wrapper
    assert "O1 <- [Solution] BehaviorSymbol_O1" in graph
    assert "[Protocol]" not in graph


def test_contract_rejects_an_unsafe_symbolic_binding() -> None:
    with pytest.raises(ValueError, match="string literals"):
        ObservableBehaviorContract(
            source_module="Protocol",
            variables=["state"],
            source_operators={"UNKNOWN": "O1"},
            symbolic_constant_bindings={"O1": "1 + 1"},
        )
    with pytest.raises(ValueError, match="source operator aliases"):
        ObservableBehaviorContract(
            source_module="Protocol",
            variables=["state"],
            symbolic_constant_bindings={"O9": '"x"'},
        )


class _StateWritingToolchain(_FakeToolchain):
    def __init__(self, jar: Path) -> None:
        super().__init__(jar)
        self.leftovers: list[bool] = []

    def tlc(self, module: str, cwd: Path, config: str | None, timeout: int,
            workers: int = 1, **kwargs: object) -> ProcessResult:
        self.leftovers.append((cwd / "states").exists())
        (cwd / "states/run").mkdir(parents=True)
        (cwd / "states/run/queue").write_bytes(b"queue")
        return super().tlc(module, cwd, config, timeout, workers, **kwargs)


def test_each_direction_starts_without_the_previous_tlc_states(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest, wrapper, contract, config = _behavior_package(tmp_path)
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"behavior test jar")
    monkeypatch.setattr(
        "tla_agent_bench.tla.probe.TLAPLUS_TOOLS_SHA256",
        hashlib.sha256(b"behavior test jar").hexdigest(),
    )
    toolchain = _StateWritingToolchain(jar)

    evaluate_task_behavior(
        manifest, wrapper, contract, config, toolchain, timeout_seconds=11
    )

    assert toolchain.leftovers == [False, False]


class _ModuleListingToolchain(_FakeToolchain):
    """Record every module in the work directory and fail each TLC run."""

    def __init__(self, jar: Path) -> None:
        super().__init__(jar)
        self.modules: set[str] = set()

    def sany(self, module: str, cwd: Path, timeout: int = 60) -> ProcessResult:
        self.modules |= {path.stem for path in cwd.glob("*.tla")}
        return super().sany(module, cwd, timeout)

    def tlc(self, module: str, *_: object, **__: object) -> ProcessResult:
        return ProcessResult(
            command=["tlc", module], exit_code=1, duration_seconds=0.01
        )


def test_every_module_that_the_comparison_writes_is_reserved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Validation must reject each name on both comparison paths."""

    from tla_agent_bench.evaluator.scoring import INTERFACE_MODULE
    from tla_agent_bench.evaluator.validation import (
        EVALUATOR_MODULE_SUFFIX,
        EVALUATOR_MODULES,
    )

    manifest, wrapper, contract, config = _behavior_package(tmp_path)
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"behavior test jar")
    monkeypatch.setattr(
        "tla_agent_bench.tla.probe.TLAPLUS_TOOLS_SHA256",
        hashlib.sha256(b"behavior test jar").hexdigest(),
    )
    toolchain = _ModuleListingToolchain(jar)
    for variables, init, step in (
        ("state", "", ""),
        ("state, aux", " /\\ aux = 0", " /\\ aux' = aux"),
    ):
        (wrapper / "Solution.tla").write_text(
            f"---- MODULE Solution ----\nEXTENDS Naturals\nCONSTANT Node\n"
            f"VARIABLES {variables}\n"
            f"Zero == 0\nInit == state = Zero{init}\n"
            f"Next == state' = 1 - state{step}\n====\n",
            encoding="utf-8",
        )
        evaluate_task_behavior(
            manifest, wrapper, contract, config, toolchain, timeout_seconds=11
        )

    written = toolchain.modules - {"Protocol"}
    cached = {name for name in written if name.endswith(EVALUATOR_MODULE_SUFFIX)}
    assert cached
    assert written - cached | {INTERFACE_MODULE.removesuffix(".tla")} == (
        EVALUATOR_MODULES
    )


def test_cache_evaluates_an_extended_constant_once(tmp_path: Path) -> None:
    """A constant table that the instance reaches through EXTENDS is cached.

    TLC evaluates such a table at each use through INSTANCE. The wrapper
    computes it once from a renamed copy and overrides the original.
    """

    (tmp_path / "Base.tla").write_text(
        "---- MODULE Base ----\nEXTENDS Naturals\nCONSTANT N\n"
        "Table == [i \\in 1..N |-> i * i]\nBound == 3\n====\n",
        encoding="utf-8",
    )
    (tmp_path / "Protocol.tla").write_text(
        "---- MODULE Protocol ----\nEXTENDS Base\nVARIABLE x\n"
        "Init == x = Table[1]\nNext == x' = x\n====\n",
        encoding="utf-8",
    )
    wrapper = tmp_path / "Wrapper.tla"
    config = tmp_path / "Wrapper.cfg"
    wrapper.write_text(
        "---- MODULE Wrapper ----\nCONSTANT N\nVARIABLE y\n"
        "Model == INSTANCE Protocol\n    WITH N <- N, x <- y\nShown == y\n====\n",
        encoding="utf-8",
    )
    config.write_text("CONSTANTS\n    N = 2\n    Bound <- [Base] Two\n", encoding="utf-8")
    try:
        _cache_constant_definitions(tmp_path, wrapper, config)
    except SemanticsUnavailable as reason:
        pytest.skip(str(reason))

    copy = (tmp_path / "BaseTlaAgentBenchCache.tla").read_text(encoding="utf-8")
    assert copy.startswith("---- MODULE BaseTlaAgentBenchCache ----")
    assert "EXTENDS BaseTlaAgentBenchCache" in (
        tmp_path / "ProtocolTlaAgentBenchCache.tla"
    ).read_text(encoding="utf-8")
    text = wrapper.read_text(encoding="utf-8")
    # The WITH clause ends before the next unindented definition.
    assert "TlaAgentBenchCacheModel == INSTANCE ProtocolTlaAgentBenchCache\n    WITH N <- N, x <- y\n\n" in text
    assert "TlaAgentBenchCacheModel_Table == TlaAgentBenchCacheModel!Table" in text
    settings = config.read_text(encoding="utf-8")
    assert "Table <- [Base] TlaAgentBenchCacheModel_Table" in settings
    # The configuration already binds `Bound`, so the copy takes that binding.
    assert "Bound <- [BaseTlaAgentBenchCache] Two" in settings
    assert "TlaAgentBenchCacheModel_Bound" not in text


class _ModuleRunToolchain(_FakeToolchain):
    """Fail both comparisons, then end each module-alone run as configured."""

    def __init__(
        self, jar: Path, candidate: int | None, source: int | None
    ) -> None:
        super().__init__(jar)
        self.exits = {
            "BehaviorWrapperGraph.tla": candidate,
            "BehaviorUpstreamGraph.tla": source,
        }
        self.comparison_exits: dict[str, int] = {}
        self.runs: list[tuple[str, bool]] = []

    def tlc(
        self, module: str, cwd: Path, config: str | None, timeout: int,
        workers: int = 1, **kwargs: object) -> ProcessResult:
        graph = kwargs.get("dump_graph")
        if module in self.exits:
            self.runs.append((module.removesuffix(".tla"), graph is not None))
        exit_code = self.exits.get(module, self.comparison_exits.get(module, 153))
        if graph is not None and exit_code == 0:
            (cwd / str(graph)).write_text(
                'digraph {\n0 [label="state = 0", style=filled];\n}\n',
                encoding="utf-8",
            )
        return ProcessResult(
            command=["tlc", module],
            exit_code=exit_code,
            timed_out=exit_code is None,
            duration_seconds=0.01,
            distinct_states=1,
        )


def _pin_fake_jar(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"behavior test jar")
    monkeypatch.setattr(
        "tla_agent_bench.tla.probe.TLAPLUS_TOOLS_SHA256",
        hashlib.sha256(b"behavior test jar").hexdigest(),
    )
    return jar


@pytest.mark.parametrize(
    ("candidate", "source", "verdict", "runs"),
    [
        (75, 0, "candidate_fault", 2),
        (75, 75, "infrastructure_error", 2),
        (75, 153, "infrastructure_error", 2),
        (0, 0, "infrastructure_error", 1),
        (153, 0, "infrastructure_error", 1),
        (None, 0, "resource_limit", 2),
        (None, None, "infrastructure_error", 2),
    ],
    ids=[
        "candidate", "both", "source-unknown", "neither", "candidate-unknown",
        "candidate-limit", "both-limits",
    ],
)
def test_only_a_stop_of_the_candidate_alone_counts_against_it(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    candidate: int | None,
    source: int | None,
    verdict: str,
    runs: int,
) -> None:
    """The exit status None is a timeout. No run writes a dump."""

    manifest, wrapper, contract, config = _behavior_package(tmp_path)
    toolchain = _ModuleRunToolchain(
        _pin_fake_jar(tmp_path, monkeypatch), candidate, source
    )

    result = evaluate_task_behavior(
        manifest, wrapper, contract, config, toolchain, timeout_seconds=11
    )

    assert {check["verdict"] for check in result["checks"].values()} == {verdict}
    assert result["behavior_equivalence_assessed"] is False
    assert toolchain.runs == [
        ("BehaviorWrapperGraph", False),
        ("BehaviorUpstreamGraph", False),
    ][:runs]


def test_attribution_keeps_a_direction_that_has_a_verdict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest, wrapper, contract, config = _behavior_package(tmp_path)
    toolchain = _ModuleRunToolchain(
        _pin_fake_jar(tmp_path, monkeypatch), candidate=75, source=0
    )
    toolchain.comparison_exits["BehaviorUpstreamToWrapper.tla"] = 0

    result = evaluate_task_behavior(
        manifest, wrapper, contract, config, toolchain, timeout_seconds=11
    )

    assert result["checks"]["source_behavior_in_candidate"]["verdict"] == "pass"
    assert "attribution" not in result["checks"]["source_behavior_in_candidate"]
    assert (
        result["checks"]["candidate_behavior_in_source"]["verdict"]
        == "candidate_fault"
    )


def test_full_graph_attribution_reuses_the_graph_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The full-graph path already ran each module alone."""

    manifest, wrapper, contract, config = _behavior_package(tmp_path)
    (wrapper / "Solution.tla").write_text(
        "---- MODULE Solution ----\nCONSTANT Node\nVARIABLES state, aux\n"
        "Init == state = 0 /\\ aux = 0\n"
        "Next == state' = 1 - state /\\ aux' = aux\n====\n",
        encoding="utf-8",
    )
    toolchain = _ModuleRunToolchain(
        _pin_fake_jar(tmp_path, monkeypatch), candidate=75, source=0
    )

    result = evaluate_task_behavior(
        manifest, wrapper, contract, config, toolchain, timeout_seconds=11
    )

    assert {check["verdict"] for check in result["checks"].values()} == {
        "candidate_fault"
    }
    assert toolchain.runs == [
        ("BehaviorUpstreamGraph", True),
        ("BehaviorWrapperGraph", True),
    ]


@pytest.mark.parametrize(
    ("exit_code", "stdout", "verdict"),
    [
        (14, "Error: The first argument of Assert evaluated to FALSE", "specification_fault"),
        (75, "Error: The second argument of \\div is 0.", "specification_fault"),
        (
            255,
            "Error: Overflow when computing 2^40\n"
            "Error: The error occurred when TLC was evaluating the nested\n"
            "expressions at the following positions:",
            "specification_fault",
        ),
        (255, "Error: symmetry values must be function records", "infrastructure_error"),
        (153, "Error: TLC threw an unexpected exception.", "infrastructure_error"),
        (75, "java.lang.OutOfMemoryError: Java heap space", "resource_limit"),
    ],
    ids=[
        "assert-14",
        "evaluation-75",
        "general-255-with-trace",
        "general-255-without-trace",
        "system-153",
        "heap",
    ],
)
def test_module_run_classifies_the_tlc_exit_status(
    tmp_path: Path,
    exit_code: int,
    stdout: str,
    verdict: str,
) -> None:
    """Only a fault inside the evaluated specification can name the candidate.

    The statuses are the `tlc2.output.EC.ExitStatus` constants of the pinned
    TLA+ Tools 1.7.4. Status 255 also covers failures before evaluation, so it
    counts only with TLC's evaluation trace.
    """

    class Toolchain:
        def sany(self, *_args, **_kwargs) -> ProcessResult:
            return ProcessResult(command=[], exit_code=0, duration_seconds=0.1)

        def tlc(self, *_args, **_kwargs) -> ProcessResult:
            return ProcessResult(
                command=[],
                exit_code=exit_code,
                duration_seconds=0.1,
                stdout=stdout,
            )

    _, result = _extract_full_graph(
        toolchain=Toolchain(),
        work=tmp_path,
        module_name="BehaviorGraph",
        protocol_module="Protocol",
        state_variables=["state"],
        contract=ObservableBehaviorContract(
            source_module="Protocol",
            variables=["state"],
        ),
        finite_config="",
        timeout_seconds=1,
        workers=1,
        dump=False,
    )

    assert result["verdict"] == verdict
