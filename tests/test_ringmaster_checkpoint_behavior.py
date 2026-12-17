from __future__ import annotations

from pathlib import Path

from tla_agent_bench.io import load_model
from tla_agent_bench.tla.behavior import (
    load_behavior_contract,
    ModuleNames,
    ObservableBehaviorContract,
    render_behavior_config,
    render_refinement_wrapper,
)


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/ringmaster-checkpoint-coordination"
SOURCE_DIR = PACKAGE / "upstream/specifications/CheckpointCoordination"


def _contract() -> ObservableBehaviorContract:
    return load_behavior_contract(PACKAGE)


def test_ringmaster_records_inherited_definitions_as_operator_overrides() -> None:
    """The source inherits both model-valued definitions through EXTENDS.

    `CheckpointCoordination` defines `NoNode` and `NoCheckpointLease` as an
    unbounded CHOOSE. The finite configuration replaces both with a model
    value. A contract that records them as config-only model values leaves the
    CHOOSE in place, and TLC then reports an infrastructure error instead of a
    behavior verdict.
    """

    contract = _contract()
    source = (SOURCE_DIR / "CheckpointCoordination.tla").read_text(encoding="utf-8")

    assert "NoNode == CHOOSE n : n \\notin Node" in source
    assert contract.source_module == "MCCheckpointCoordination"
    assert contract.nullary_operator_overrides == {
        "NoCheckpointLease": "NoCheckpointLease",
        "NoNode": "NoNode",
    }
    assert contract.config_model_values == {}
    # Both finite scope operators are copied from the pinned source, so the
    # wrapper bounds `Nat` and `LogIndex` exactly as the source configuration
    # does.
    assert contract.config_scope_operators == {
        "O2": "1..MaxLog",
        "O3": "0..MaxNat",
    }
    assert contract.exported_operator_substitutions == {
        "LogIndex": "O2",
        "Nat": "O3",
    }
    mc_source = (SOURCE_DIR / "MCCheckpointCoordination.tla").read_text(
        encoding="utf-8"
    )
    # Each scope operator copies one source definition under its public alias.
    source_names = {alias: name for name, alias in contract.source_operators.items()}
    for name, expression in contract.config_scope_operators.items():
        assert f"{source_names[name]} == {expression}" in mc_source


def test_ringmaster_wrapper_binds_each_module_the_way_it_declares() -> None:
    contract = _contract()
    # Both modules reach `Nat` and `LogIndex` through EXTENDS, so SANY reports
    # each as a definition of the module that instantiates it.
    inherited = frozenset({"Nat", "LogIndex", "O3", "O2"})
    module_names = {
        "MCCheckpointCoordination": ModuleNames(
            constants=frozenset({"Majority", "MaxLog", "MaxNat", "Node"}),
            definitions=inherited.union({"NoNode", "NoCheckpointLease"}),
            nullary_definitions=frozenset({"NoNode", "NoCheckpointLease"}),
        ),
        # One candidate declares the same two names as constants instead.
        "Solution": ModuleNames(
            constants=frozenset(
                {
                    "Majority",
                    "MaxLog",
                    "MaxNat",
                    "Node",
                    "NoNode",
                    "NoCheckpointLease",
                }
            ),
            definitions=inherited,
        ),
    }
    wrapper = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module=contract.source_module,
        target_module=contract.wrapper_module,
        contract=contract,
        module_names=module_names,
    )
    config = render_behavior_config(
        (PACKAGE / "hidden-eval-data/behavior.cfg").read_text(encoding="utf-8"),
        nullary_operator_overrides=contract.nullary_operator_overrides,
        declared_constants=contract.constants,
        instantiated_modules=(contract.source_module, contract.wrapper_module),
        exported_operator_substitutions=contract.exported_operator_substitutions,
        module_names=module_names,
    )

    assert "BehaviorOverride_NoNode" in wrapper
    assert "NoNode <- BehaviorOverride_NoNode" in wrapper
    assert "NoCheckpointLease <- BehaviorOverride_NoCheckpointLease" in wrapper
    for name in ("NoNode", "NoCheckpointLease"):
        assert (
            f"{name} <- [MCCheckpointCoordination] BehaviorOverride_{name}"
            in config
        )
        assert f"{name} <- [Solution] BehaviorOverride_{name}" not in config
        assert f"BehaviorOverride_{name} = {name}" in config
    for module in ("MCCheckpointCoordination", "Solution"):
        assert f"Nat <- [{module}] O3" in config
        assert f"LogIndex <- [{module}] O2" in config
