"""The SASwap behavior wrapper must own the finite source values."""

from pathlib import Path

from tla_agent_bench.io import load_model
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    render_behavior_config,
    render_refinement_wrapper,
)


ROOT = Path(__file__).resolve().parents[1]
TASK = ROOT / "dataset/tasks/saswap-succinct-atomic-swap"
FINITE_VALUES = {
    "const_BLOCKS_PER_DAY": "1",
    "const_MAX_DAYS_STALLING": "1",
    "const_PARTICIPANTS_IRRATIONAL": "FALSE",
    "const_STEALTHY_SEND_POSSIBLE": "FALSE",
}


def test_saswap_wrapper_defines_each_finite_source_value() -> None:
    contract = load_model(
        TASK / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )

    assert contract.config_scope_operators == FINITE_VALUES
    wrapper = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module=contract.source_module,
        target_module=contract.wrapper_module,
        contract=contract,
    )
    for name, value in FINITE_VALUES.items():
        assert f"{name} == {value}" in wrapper


def test_saswap_config_binds_public_constants_to_wrapper_values() -> None:
    contract = load_model(
        TASK / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )
    finite_config = (
        TASK / "hidden-eval-data/behavior.cfg"
    ).read_text(encoding="utf-8")

    rendered = render_behavior_config(
        finite_config,
        declared_constants=contract.constants,
        config_scope_substitutions=contract.config_scope_substitutions,
    )
    for name, target in contract.config_scope_substitutions.items():
        assert f"{name} <- {target}" in rendered
