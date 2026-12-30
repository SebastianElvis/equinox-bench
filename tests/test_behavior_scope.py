from __future__ import annotations

from pathlib import Path

import pytest

from tla_agent_bench.io import load_model
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    load_behavior_contract,
    render_behavior_config,
    render_graph_config,
    render_graph_wrapper,
    render_refinement_wrapper,
    validate_symmetry_config,
)


ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "dataset/tasks"


def _contract(task: str) -> ObservableBehaviorContract:
    return load_behavior_contract(TASKS / task)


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
        "Node": "O2",
        "initiator": "O1",
        "R": "O3",
    }
    wrapper = _wrapper(contract)
    assert 'O2 == {"a", "b", "c"}' in wrapper
    assert "O1 == CHOOSE n \\in O2 : TRUE" in wrapper
    assert "O3 == [edge \\in (O2 \\X O2) |->" in wrapper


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
        "O1": "{k1, k2}"
    }
    assert contract.config_scope_substitutions == {
        "RM": "O1"
    }
    assert "O1 == {k1, k2}" in _wrapper(contract)


def test_sdp_wrapper_owns_all_checker_constants() -> None:
    contract = _contract("sdp-zero-trust-access-protocol")

    assert len(contract.config_scope_operators) == 9
    assert len(contract.config_scope_substitutions) == 9
    wrapper = _wrapper(contract)
    for name, expression in contract.config_scope_operators.items():
        assert f"{name} == {expression}" in wrapper


@pytest.mark.parametrize(
    ("task_id", "source_config_name", "public_constraint"),
    [
        ("disruptor-mpmc", "Disruptor_MPMC.cfg", "O12"),
        ("disruptor-spmc", "Disruptor_SPMC.cfg", "O8"),
    ],
)
def test_disruptor_comparison_uses_pinned_constraint_in_both_graphs(
    task_id: str,
    source_config_name: str,
    public_constraint: str,
) -> None:
    package = TASKS / task_id
    contract = load_behavior_contract(package)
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
    )
    candidate_graph = render_graph_wrapper(
        module_name="BehaviorWrapperGraph",
        protocol_module=contract.wrapper_module,
        state_variables=contract.variables,
        contract=contract,
    )
    source_graph_config = render_graph_config(
        small_config,
        contract=contract,
        protocol_module=contract.source_module,
    )
    candidate_graph_config = render_graph_config(
        small_config,
        contract=contract,
        protocol_module=contract.wrapper_module,
    )

    assert "BehaviorStateConstraint == Model!StateConstraint" in source_graph
    assert f"Source == INSTANCE {contract.source_module}" in candidate_graph
    assert "BehaviorStateConstraint == Source!StateConstraint" in candidate_graph
    assert f"Model!{public_constraint}" not in candidate_graph
    reverse = render_refinement_wrapper(
        module_name="BehaviorWrapperToUpstream",
        source_module=contract.wrapper_module,
        target_module=contract.source_module,
        contract=contract,
    )
    assert "BehaviorStateConstraint == Target!StateConstraint" in reverse
    assert f"Source!{public_constraint}" not in reverse
    assert source_graph_config.count("CONSTRAINT BehaviorStateConstraint") == 1
    assert candidate_graph_config.count("CONSTRAINT BehaviorStateConstraint") == 1


def test_comparison_rejects_a_candidate_only_scope() -> None:
    contract = load_behavior_contract(TASKS / "disruptor-mpmc")
    contract = contract.model_copy(update={"source_state_constraint": None})
    with pytest.raises(ValueError, match="no evaluator-owned scope"):
        render_graph_config(
            "", contract=contract, protocol_module=contract.wrapper_module
        )


def test_ewd840_scope_keeps_the_state_order() -> None:
    contract = _contract("ewd840-ring-termination")

    assert contract.source_variables == {
        "active": "V1",
        "color": "V2",
        "tpos": "V3",
        "tcolor": "V4",
    }
    required_wrapper = _wrapper(contract)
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


def test_qspinlock_scope_uses_the_public_symmetry_alias() -> None:
    package = TASKS / "linux-qspinlock"
    contract = load_behavior_contract(package)
    source_config = (package / "upstream/qspinlock.cfg").read_text(encoding="utf-8")
    small_config = (
        package / "task-input/configurations/small.cfg"
    ).read_text(encoding="utf-8")
    behavior_config = (
        package / "hidden-eval-data/behavior.cfg"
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
        validate_symmetry_config(small_config.replace("SYMMETRY O13\n", ""), contract)


def test_qspinlock_renderers_apply_each_symmetry_name() -> None:
    package = TASKS / "linux-qspinlock"
    contract = load_behavior_contract(package)
    finite_config = (
        package / "hidden-eval-data/behavior.cfg"
    ).read_text(encoding="utf-8")

    source_graph = render_graph_wrapper(
        module_name="BehaviorUpstreamGraph",
        protocol_module=contract.source_module,
        state_variables=list(contract.source_variables),
        contract=contract,
    )
    candidate_graph = render_graph_wrapper(
        module_name="BehaviorWrapperGraph",
        protocol_module=contract.wrapper_module,
        state_variables=contract.variables,
        contract=contract,
    )
    source_graph_config = render_graph_config(
        finite_config,
        contract=contract,
        protocol_module=contract.source_module,
    )
    candidate_graph_config = render_graph_config(
        finite_config,
        contract=contract,
        protocol_module=contract.wrapper_module,
    )

    assert "BehaviorSymmetry == Model!Perms" in source_graph
    assert "BehaviorSymmetry == Model!O13" in candidate_graph
    assert source_graph_config.count("SYMMETRY BehaviorSymmetry") == 1
    assert candidate_graph_config.count("SYMMETRY BehaviorSymmetry") == 1

    direct = _wrapper(contract)
    direct_config = render_behavior_config(
        finite_config,
        symmetry_operator="BehaviorSymmetry",
    )
    assert "BehaviorSymmetry == Source!Perms" in direct
    assert direct_config.count("SYMMETRY BehaviorSymmetry") == 1


def test_paxos_scope_defines_the_ballot_set() -> None:
    contract = _contract("paxos-model-checker")

    assert contract.config_scope_operators["O8"] == "0..1"
    assert "O8 == 0..1" in _wrapper(contract)


@pytest.mark.parametrize(
    "task_name",
    ["pingcap-collapse-rollbacks", "pingcap-percolator"],
)
def test_pingcap_scope_copies_test1(task_name: str) -> None:
    package = TASKS / task_name
    contract = load_behavior_contract(package)
    operators = {
        "Key": "{1, 2, 3}",
        "Client": "{c1, c2, c3}",
        "ClientPrimaryKey": "c1 :> 1 @@ c2 :> 1 @@ c3 :> 1",
    }
    substitutions = {
        "KEY": "Key",
        "CLIENT": "Client",
        "CLIENT_PRIMARY_KEY": "ClientPrimaryKey",
    }

    assert contract.config_scope_constants == ["c1", "c2", "c3"]
    assert contract.config_scope_operators == operators
    assert contract.config_scope_substitutions == substitutions

    test1 = next((package / "upstream").glob("*/Test1.tla")).read_text(
        encoding="utf-8"
    )
    wrapper = _wrapper(contract)
    for name, expression in operators.items():
        assert f"{name} == {expression}" in test1
        assert f"{name} == {expression}" in wrapper

    assert "CONSTANTS CLIENT, CLIENT_PRIMARY_KEY, KEY, c1, c2, c3" in wrapper
    config = render_behavior_config(
        (package / "hidden-eval-data/behavior.cfg").read_text(encoding="utf-8"),
        declared_constants=contract.constants,
        config_model_values=contract.config_model_values,
        config_scope_substitutions=contract.config_scope_substitutions,
    )
    for name, target in substitutions.items():
        assert f"{name} <- {target}" in config


def test_saswap_scope_defines_each_finite_value() -> None:
    contract = _contract("saswap-succinct-atomic-swap")
    finite_values = {
        "O1": "1",
        "O2": "1",
        "O3": "FALSE",
        "O4": "FALSE",
    }

    assert contract.config_scope_operators == finite_values
    wrapper = _wrapper(contract)
    for name, value in finite_values.items():
        assert f"{name} == {value}" in wrapper

    config = render_behavior_config(
        (TASKS / "saswap-succinct-atomic-swap/hidden-eval-data/behavior.cfg").read_text(
            encoding="utf-8"
        ),
        declared_constants=contract.constants,
        config_scope_substitutions=contract.config_scope_substitutions,
    )
    for name, target in contract.config_scope_substitutions.items():
        assert f"{name} <- {target}" in config


def test_nano_scope_uses_public_state_aliases() -> None:
    contract = _contract("tlaplus-nano-blockchain-small")

    assert contract.config_scope_operators["N"] == (
        "INSTANCE Nano WITH KeyPair <- O2, Ownership <- O3, "
        "distributedLedger <- V1, lastHash <- V3, received <- V4"
    )
    assert "V2[hash]" in contract.config_scope_operators["HashOf"]
    assert "hashFunction" not in contract.config_scope_operators["HashOf"]
    assert "V2' = [V2 EXCEPT" in contract.config_scope_operators[
        "O1"
    ]

    scope = _wrapper(contract).split("Source == INSTANCE", maxsplit=1)[0]
    assert (
        "N == INSTANCE Nano WITH KeyPair <- O2, Ownership <- O3, "
        "distributedLedger <- V1, lastHash <- V3, received <- V4"
    ) in scope
    assert "hashFunction" not in scope
