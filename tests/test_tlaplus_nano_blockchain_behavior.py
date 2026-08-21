"""The Nano behavior scope must use the public state aliases."""

from __future__ import annotations

from pathlib import Path

from tla_agent_bench.io import load_model
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    render_refinement_wrapper,
)


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/tlaplus-nano-blockchain-small"


def test_nano_scope_applies_the_source_candidate_state_rename() -> None:
    contract = load_model(
        PACKAGE / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )

    assert contract.config_scope_operators["N"] == (
        "INSTANCE Nano WITH distributedLedger <- V1, "
        "lastHash <- V3, received <- V4"
    )
    assert "V2[hash]" in contract.config_scope_operators["HashOf"]
    assert "hashFunction" not in contract.config_scope_operators["HashOf"]
    assert "V2' = [V2 EXCEPT" in contract.config_scope_operators[
        "CalculateHashImpl"
    ]

    wrapper = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module=contract.source_module,
        target_module=contract.wrapper_module,
        contract=contract,
    )
    scope = wrapper.split("Source == INSTANCE", maxsplit=1)[0]
    assert (
        "N == INSTANCE Nano WITH distributedLedger <- V1, "
        "lastHash <- V3, received <- V4"
    ) in scope
    assert "hashFunction" not in scope
