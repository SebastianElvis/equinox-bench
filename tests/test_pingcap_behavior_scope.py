"""The PingCAP behavior wrappers must own the finite source scope."""

from __future__ import annotations

from pathlib import Path

import pytest

from tla_agent_bench.io import load_model
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    render_behavior_config,
    render_refinement_wrapper,
)


ROOT = Path(__file__).resolve().parents[1]
TASK_ROOT = ROOT / "dataset/tasks"
TASKS = (
    "pingcap-collapse-rollbacks",
    "pingcap-percolator",
)
SCOPE_OPERATORS = {
    "Key": "{1, 2, 3}",
    "Client": "{c1, c2, c3}",
    "ClientPrimaryKey": "c1 :> 1 @@ c2 :> 1 @@ c3 :> 1",
}
SCOPE_SUBSTITUTIONS = {
    "KEY": "Key",
    "CLIENT": "Client",
    "CLIENT_PRIMARY_KEY": "ClientPrimaryKey",
}


@pytest.mark.parametrize("task_name", TASKS)
def test_pingcap_wrapper_copies_the_test1_scope(task_name: str) -> None:
    package = TASK_ROOT / task_name
    contract = load_model(
        package / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )

    assert contract.config_scope_constants == ["c1", "c2", "c3"]
    assert contract.config_scope_operators == SCOPE_OPERATORS
    assert contract.config_scope_substitutions == SCOPE_SUBSTITUTIONS

    test1 = next((package / "upstream").glob("*/Test1.tla")).read_text(
        encoding="utf-8"
    )
    for name, expression in SCOPE_OPERATORS.items():
        assert f"{name} == {expression}" in test1

    wrapper = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module=contract.source_module,
        target_module=contract.wrapper_module,
        contract=contract,
    )
    assert "CONSTANTS CLIENT, CLIENT_PRIMARY_KEY, KEY, c1, c2, c3" in wrapper
    for name, expression in SCOPE_OPERATORS.items():
        assert f"{name} == {expression}" in wrapper

    config = render_behavior_config(
        (package / "hidden-eval-data/behavior.cfg").read_text(encoding="utf-8"),
        declared_constants=contract.constants,
        config_model_values=contract.config_model_values,
        config_scope_substitutions=contract.config_scope_substitutions,
    )
    for name, target in SCOPE_SUBSTITUTIONS.items():
        assert f"{name} <- {target}" in config
