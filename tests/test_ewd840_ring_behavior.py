"""The EWD840 ring adapter must preserve the prompt state order."""

from __future__ import annotations

from pathlib import Path

from tla_agent_bench.io import load_model
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    render_refinement_wrapper,
)


ROOT = Path(__file__).resolve().parents[1]
TASK = ROOT / "dataset/tasks/ewd840-ring-termination"


def test_ring_adapter_maps_the_token_position_before_the_token_color() -> None:
    contract = load_model(
        TASK / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )

    assert contract.source_variables == {
        "active": "V1",
        "color": "V2",
        "tpos": "V3",
        "tcolor": "V4",
    }

    required_wrapper = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module=contract.source_module,
        target_module=contract.wrapper_module,
        contract=contract,
    )
    source_instance = required_wrapper.split("Target == INSTANCE", maxsplit=1)[0]
    assert "tpos <- V3" in source_instance
    assert "tcolor <- V4" in source_instance

    extra_wrapper = render_refinement_wrapper(
        module_name="BehaviorWrapperToUpstream",
        source_module=contract.wrapper_module,
        target_module=contract.source_module,
        contract=contract,
    )
    target_instance = extra_wrapper.split("Target == INSTANCE", maxsplit=1)[1]
    assert "tpos <- V3" in target_instance
    assert "tcolor <- V4" in target_instance
