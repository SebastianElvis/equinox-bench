"""The Linux qspinlock task must keep the source symmetry reduction."""

from pathlib import Path

import pytest

from tla_agent_bench.io import load_model
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    render_behavior_config,
    render_graph_config,
    render_graph_wrapper,
    render_refinement_wrapper,
    validate_symmetry_config,
)


ROOT = Path(__file__).resolve().parents[1]
TASK = ROOT / "dataset/tasks/linux-qspinlock"


def test_small_config_uses_the_public_source_symmetry_alias() -> None:
    contract = load_model(
        TASK / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )
    source_config = (TASK / "upstream/qspinlock.cfg").read_text(encoding="utf-8")
    small_config = (
        TASK / "task-input/configurations/small.cfg"
    ).read_text(encoding="utf-8")
    behavior_config = (
        TASK / "hidden-eval-data/behavior.cfg"
    ).read_text(encoding="utf-8")

    assert contract.source_operators["Perms"] == "O13"
    assert contract.source_symmetry_operator == "Perms"
    assert contract.wrapper_symmetry_operator == "O13"
    assert "SYMMETRY\tPerms" in source_config
    assert "SYMMETRY O13" in small_config
    assert "SYMMETRY O13" in behavior_config
    validate_symmetry_config(small_config, contract)
    validate_symmetry_config(behavior_config, contract)

    with pytest.raises(ValueError, match="expected O13"):
        validate_symmetry_config(
            small_config.replace("SYMMETRY O13\n", ""),
            contract,
        )


def test_behavior_renderers_apply_each_qspinlock_symmetry_name() -> None:
    contract = load_model(
        TASK / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )
    finite_config = (
        TASK / "hidden-eval-data/behavior.cfg"
    ).read_text(encoding="utf-8")
    source_variables = list(contract.source_variables)

    source_graph = render_graph_wrapper(
        module_name="BehaviorUpstreamGraph",
        protocol_module=contract.source_module,
        state_variables=source_variables,
        contract=contract,
        state_constraint=None,
    )
    candidate_graph = render_graph_wrapper(
        module_name="BehaviorWrapperGraph",
        protocol_module=contract.wrapper_module,
        state_variables=contract.variables,
        contract=contract,
        state_constraint=None,
    )
    source_graph_config = render_graph_config(
        finite_config,
        contract=contract,
        protocol_module=contract.source_module,
        state_constraint=None,
    )
    candidate_graph_config = render_graph_config(
        finite_config,
        contract=contract,
        protocol_module=contract.wrapper_module,
        state_constraint=None,
    )

    assert "BehaviorSymmetry == Model!Perms" in source_graph
    assert "BehaviorSymmetry == Model!O13" in candidate_graph
    assert source_graph_config.count("SYMMETRY BehaviorSymmetry") == 1
    assert candidate_graph_config.count("SYMMETRY BehaviorSymmetry") == 1

    direct = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module=contract.source_module,
        target_module=contract.wrapper_module,
        contract=contract,
    )
    direct_config = render_behavior_config(
        finite_config,
        symmetry_operator="BehaviorSymmetry",
    )
    assert "BehaviorSymmetry == Source!Perms" in direct
    assert direct_config.count("SYMMETRY BehaviorSymmetry") == 1
