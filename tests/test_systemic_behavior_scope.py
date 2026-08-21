"""The behavior wrappers must own each checker-root finite scope."""

from __future__ import annotations

from pathlib import Path

from tla_agent_bench.io import load_model
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    render_refinement_wrapper,
)


ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "dataset/tasks"


def _contract(task: str) -> ObservableBehaviorContract:
    return load_model(
        TASKS / task / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )


def _wrapper(contract: ObservableBehaviorContract) -> str:
    return render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module=contract.source_module,
        target_module=contract.wrapper_module,
        contract=contract,
    )


def test_echo_wrapper_owns_the_checker_scope() -> None:
    contract = _contract("echo-wave-checker")

    assert contract.nullary_operator_overrides == {"NoNode": "NoNode"}
    assert contract.config_scope_substitutions == {
        "Node": "N1",
        "initiator": "I1",
        "R": "R1",
    }
    wrapper = _wrapper(contract)
    assert 'N1 == {"a", "b", "c"}' in wrapper
    assert "I1 == CHOOSE n \\in N1 : TRUE" in wrapper
    assert "R1 == [edge \\in (N1 \\X N1) |->" in wrapper


def test_nonblocking_commit_uses_public_candidate_paths() -> None:
    contract = _contract("nonblocking-atomic-commit")

    assert contract.source_init_operator_path == ["InitNB"]
    assert contract.source_next_operator_path == ["progNNB"]
    assert contract.wrapper_init_operator_path == []
    assert contract.wrapper_next_operator_path == []
    wrapper = _wrapper(contract)
    assert "Source!InitNB" in wrapper
    assert "Source!progNNB" in wrapper
    assert "Target!Init" in wrapper
    assert "Target!Next" in wrapper


def test_resolved_ts_wrapper_owns_the_model_value_set() -> None:
    contract = _contract("pingcap-resolved-ts")

    assert contract.config_scope_operators == {
        "const_1571478437097222000": "{k1, k2}"
    }
    assert contract.config_scope_substitutions == {
        "RM": "const_1571478437097222000"
    }
    assert "const_1571478437097222000 == {k1, k2}" in _wrapper(contract)


def test_sdp_wrapper_owns_all_checker_constants() -> None:
    contract = _contract("sdp-zero-trust-access-protocol")

    assert len(contract.config_scope_operators) == 9
    assert len(contract.config_scope_substitutions) == 9
    wrapper = _wrapper(contract)
    for name, expression in contract.config_scope_operators.items():
        assert f"{name} == {expression}" in wrapper
