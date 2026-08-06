from __future__ import annotations

from pathlib import Path

import pytest

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    extract_constant_config,
)
from tla_agent_bench.io import load_model


ROOT = Path(__file__).resolve().parents[1]
TASKS = {
    "vsr-view-change-incremental-resend": {
        "module": "VR_INC_RESEND",
        "root": (
            "upstream/vsr-revisited/paper/analysis/01-view-changes/"
            "VR_INC_RESEND.tla"
        ),
        "view_variables": [
            "rep_sent_svc",
            "rep_sent_dvc",
            "rep_sent_sv",
            "rep_recv_dvc",
        ],
    },
    "vsr-view-change-assume-new-view-change": {
        "module": "VR_ASSUME_NEWVIEWCHANGE",
        "root": (
            "upstream/vsr-revisited/paper/analysis/01-view-changes/"
            "VR_ASSUME_NEWVIEWCHANGE.tla"
        ),
        "view_variables": ["rep_sent_dvc", "rep_sent_sv"],
    },
}

CONSTANTS = [
    "ReplicaCount",
    "Values",
    "StartViewOnTimerLimit",
    "NoProgressChangeLimit",
    "Normal",
    "ViewChange",
    "PrepareMsg",
    "PrepareOkMsg",
    "StartViewChangeMsg",
    "DoViewChangeMsg",
    "StartViewMsg",
    "Nil",
]

COMMON_VARIABLES = [
    "replicas",
    "messages",
    "rep_status",
    "rep_log",
    "rep_view_number",
    "rep_op_number",
    "rep_commit_number",
    "rep_peer_op_number",
    "rep_last_normal_view",
]

TAIL_VARIABLES = [
    "no_progress",
    "no_progress_ctr",
    "aux_svc",
    "aux_client_acked",
]


@pytest.mark.parametrize("task_id", TASKS)
def test_vsr_variant_contract_matches_exact_upstream_declarations(
    task_id: str,
) -> None:
    metadata = TASKS[task_id]
    package = ROOT / "dataset" / "tasks" / task_id
    task, result = validate_intake_task(package / "hidden-eval-data/manifest.yaml")
    contract = load_model(
        package / "hidden-eval-data/source-adapter.yaml", ObservableBehaviorContract
    )

    assert task.task_id == task_id
    assert result["prompt_verified"] is True
    assert contract.source_module == metadata["module"]
    assert contract.wrapper_module == "Solution"
    assert contract.constants == CONSTANTS
    # A scored task hides its source names, so the contract carries public
    # aliases and maps every source variable to one. The map keys therefore
    # state the exact upstream declarations.
    assert sorted(contract.source_variables) == sorted(
        [
            *COMMON_VARIABLES,
            *metadata["view_variables"],
            *TAIL_VARIABLES,
        ]
    )
    assert sorted(contract.variables) == sorted(contract.source_variables.values())
    assert contract.source_state_constraint is None
    assert contract.wrapper_state_constraint is None


@pytest.mark.parametrize("task_id", TASKS)
def test_vsr_variant_scope_is_three_replicas_and_one_timer_change(
    task_id: str,
) -> None:
    package = ROOT / "dataset" / "tasks" / task_id
    finite_config = (package / "hidden-eval-data/behavior.cfg").read_text(encoding="utf-8")
    constants = extract_constant_config(finite_config)

    assert "ReplicaCount = 3" in constants
    assert "Values = {v1}" in constants
    assert "StartViewOnTimerLimit = 1" in constants
    assert "NoProgressChangeLimit = 0" in constants
    assert "SPECIFICATION" not in constants
    assert "INVARIANT" not in constants


@pytest.mark.parametrize("task_id", TASKS)
def test_vsr_variant_gold_is_a_module_header_rename_only(task_id: str) -> None:
    metadata = TASKS[task_id]
    package = ROOT / "dataset" / "tasks" / task_id
    source_text = (package / metadata["root"]).read_text(encoding="utf-8")
    old_header = f"MODULE {metadata['module']}"
    new_header = "MODULE Solution"

    assert source_text.count(old_header) == 1
    source_candidate = source_text.replace(old_header, new_header, 1)
    assert source_candidate.count(new_header) == 1
    assert source_candidate.replace(new_header, old_header, 1) == source_text
    assert "\nReceiveHigherDVC ==" in source_text


def test_variant_sources_retain_their_distinguishing_view_change_rules() -> None:
    inc_package = ROOT / "dataset/tasks/vsr-view-change-incremental-resend"
    assume_package = (
        ROOT / "dataset/tasks/vsr-view-change-assume-new-view-change"
    )
    incremental = (inc_package / TASKS[inc_package.name]["root"]).read_text(
        encoding="utf-8"
    )
    assume = (assume_package / TASKS[assume_package.name]["root"]).read_text(
        encoding="utf-8"
    )

    assert "\nResendSVC ==" in incremental
    assert "\nResendSVC ==" not in assume
    assert "![r] = View(r) + 1" in incremental
    assert "![r] = m.view_number" in assume


def test_variant_prompts_expose_the_exact_source_api() -> None:
    inc_prompt = (
        ROOT / "dataset/tasks/vsr-view-change-incremental-resend/task-input/prompt.md"
    ).read_text(encoding="utf-8")
    assume_prompt = (
        ROOT
        / "dataset/tasks/vsr-view-change-assume-new-view-change/task-input/prompt.md"
    ).read_text(encoding="utf-8")

    # The prompts are anonymized, so they name public aliases and never a
    # source identifier. That is the property worth asserting now.
    for source_name in ("ReceiveMatchingSVC", "ResendSVC", "SendDVC"):
        assert f"`{source_name}`" not in inc_prompt
    assert "`rep_svc_recv`" not in assume_prompt
    assert "`rep_dvc_recv`" not in assume_prompt
    # The variant keeps exactly two view variables. The prompt names their
    # public aliases, so read the aliases from the contract and check those.
    contract = load_model(
        ROOT
        / "dataset/tasks/vsr-view-change-assume-new-view-change"
        / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )
    aliases = [
        contract.source_variables[name]
        for name in TASKS["vsr-view-change-assume-new-view-change"]["view_variables"]
    ]
    for alias in aliases:
        assert f"`{alias}`" in assume_prompt
