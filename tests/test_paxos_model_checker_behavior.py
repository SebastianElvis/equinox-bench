"""The Paxos behavior scope must define the ballot set in wrapper scope."""

from pathlib import Path

from tla_agent_bench.io import load_model
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    render_refinement_wrapper,
)


ROOT = Path(__file__).resolve().parents[1]
TASK = ROOT / "dataset/tasks/paxos-model-checker"


def test_paxos_ballot_scope_does_not_use_a_module_local_name() -> None:
    contract = load_model(
        TASK / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )

    assert contract.config_scope_operators["MCBallot"] == "0..1"
    wrapper = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module=contract.source_module,
        target_module=contract.wrapper_module,
        contract=contract,
    )
    assert "MCBallot == 0..1" in wrapper
