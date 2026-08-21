"""The Disruptor controls must keep each source state constraint."""

from pathlib import Path

import pytest

from tla_agent_bench.io import load_model
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    render_graph_config,
    render_graph_wrapper,
)


ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "dataset/tasks"


@pytest.mark.parametrize(
    ("task_id", "source_config_name", "public_constraint"),
    [
        ("disruptor-mpmc", "Disruptor_MPMC.cfg", "O12"),
        ("disruptor-spmc", "Disruptor_SPMC.cfg", "O8"),
    ],
)
def test_small_config_uses_the_public_source_constraint_alias(
    task_id: str,
    source_config_name: str,
    public_constraint: str,
) -> None:
    package = TASKS / task_id
    contract = load_model(
        package / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )
    source_config = (
        package / "upstream/specifications/Disruptor" / source_config_name
    ).read_text(encoding="utf-8")
    small_config = (
        package / "task-input/configurations/small.cfg"
    ).read_text(encoding="utf-8")

    assert "CONSTRAINT\n  StateConstraint" in source_config
    assert contract.source_state_constraint == "StateConstraint"
    assert contract.source_operators["StateConstraint"] == public_constraint
    assert contract.wrapper_state_constraint == public_constraint
    assert f"CONSTRAINT {public_constraint}" in small_config

    source_graph = render_graph_wrapper(
        module_name="BehaviorUpstreamGraph",
        protocol_module=contract.source_module,
        state_variables=list(contract.source_variables),
        contract=contract,
        state_constraint=contract.source_state_constraint,
    )
    candidate_graph = render_graph_wrapper(
        module_name="BehaviorWrapperGraph",
        protocol_module=contract.wrapper_module,
        state_variables=contract.variables,
        contract=contract,
        state_constraint=contract.wrapper_state_constraint,
    )
    source_graph_config = render_graph_config(
        small_config,
        contract=contract,
        protocol_module=contract.source_module,
        state_constraint=contract.source_state_constraint,
    )
    candidate_graph_config = render_graph_config(
        small_config,
        contract=contract,
        protocol_module=contract.wrapper_module,
        state_constraint=contract.wrapper_state_constraint,
    )

    assert "BehaviorStateConstraint == Model!StateConstraint" in source_graph
    assert f"BehaviorStateConstraint == Model!{public_constraint}" in candidate_graph
    assert source_graph_config.count("CONSTRAINT BehaviorStateConstraint") == 1
    assert candidate_graph_config.count("CONSTRAINT BehaviorStateConstraint") == 1
