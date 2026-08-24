from __future__ import annotations

from pathlib import Path

import pytest

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    extract_constant_config,
)
from tla_agent_bench.io import load_model
from tla_agent_bench.models import ProcessResult
from tla_toolkit.toolchain import sany_succeeded


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/abstract-thread-barrier"
SOURCE = PACKAGE / "upstream/specifications/barriers/APBarrier.tla"
DEPENDENCY = PACKAGE / "upstream/specifications/barriers/Barrier.tla"


def test_abstract_barrier_contract_covers_the_complete_root_state() -> None:
    task, result = validate_intake_task(PACKAGE / "hidden-eval-data/manifest.yaml")
    contract = load_model(
        PACKAGE / "hidden-eval-data/source-adapter.yaml", ObservableBehaviorContract
    )

    assert task.task_id == "abstract-thread-barrier"
    assert result["prompt_verified"] is True
    assert contract.source_module == "APBarrier"
    assert contract.wrapper_module == "Solution"
    assert contract.constants == ["N"]
    # A scored task hides its source names. The contract maps every source
    # variable to a public alias, so the map keys state the source state.
    assert sorted(contract.source_variables) == sorted(
        ["pc"]
    )
    assert sorted(contract.variables) == sorted(contract.source_variables.values())
    assert contract.init_operator == "Init"
    assert contract.next_operator == "Next"
    assert contract.source_state_constraint is None
    assert contract.wrapper_state_constraint is None


def test_abstract_barrier_scope_is_the_exact_imported_config_assignment() -> None:
    imported = (
        PACKAGE / "upstream/specifications/barriers/APBarrier.cfg"
    ).read_text(encoding="utf-8")
    finite = (PACKAGE / "hidden-eval-data/behavior.cfg").read_text(encoding="utf-8")

    assert extract_constant_config(imported) == finite.strip()
    assert finite.strip() == "CONSTANT N = 6"
    assert "SPECIFICATION" not in finite
    assert "INVARIANT" not in finite


def test_abstract_barrier_gold_wrapper_is_header_rename_only() -> None:
    source_text = SOURCE.read_text(encoding="utf-8")
    old_header = (
        "------------------------------- MODULE APBarrier "
        "-------------------------------"
    )
    new_header = (
        "------------------------------- MODULE Solution "
        "--------------------------------"
    )

    assert source_text.count(old_header) == 1
    source_candidate = source_text.replace(old_header, new_header, 1)
    assert source_candidate.count(new_header) == 1
    assert source_candidate.replace(new_header, old_header, 1) == source_text


def test_source_actions_and_properties_remain_dependency_defined() -> None:
    root = SOURCE.read_text(encoding="utf-8")
    dependency = DEPENDENCY.read_text(encoding="utf-8")

    assert "INSTANCE Barrier" in root
    assert "Init ==" not in root
    assert "Next ==" not in root
    assert "b0(self) ==" not in root
    assert "b1 ==" not in root
    assert "b0(self) ==" in dependency
    assert "b1 ==" in dependency
    assert "\\/ \\E p \\in ProcSet : b0(p)" in dependency
    assert "\\/ b1" in dependency
    assert "TypeOK ==" in dependency
    assert "BarrierProperty ==" in dependency


def test_prompt_observable_api_matches_the_source_and_imported_checker() -> None:
    prompt = (PACKAGE / "task-input/prompt.md").read_text(encoding="utf-8")

    contract = load_model(
        PACKAGE / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )

    # A constant keeps its own name, because the finite configuration binds it.
    assert "- Constants: `N`" in prompt
    # The prompt is anonymized, so it names the public aliases and never the
    # source names. `Init`, `Next`, and `Spec` stay public.
    assert f"- Variables: `{contract.source_variables['pc']}`" in prompt
    operator_list = next(
        line for line in prompt.splitlines() if line.startswith("- Operators:")
    )
    assert all(f"`{name}`" in operator_list for name in ("Init", "Next", "Spec"))
    for source_name in ("pc", "TypeOK", "BarrierProperty", "b0", "b1"):
        assert f"`{source_name}`" not in prompt
    assert "N, VARIABLES, pc" not in prompt


def test_sany_accepts_the_upstream_duplicate_vars_warning_only() -> None:
    result = ProcessResult(
        command=["sany", "APBarrier.tla"],
        exit_code=0,
        stdout=(
            "Semantic errors:\n\n"
            "*** Warnings: 1\n\n"
            "Multiple declarations or definitions for symbol vars."
        ),
        duration_seconds=0.1,
    )

    assert sany_succeeded(result)


@pytest.mark.parametrize(
    ("exit_code", "stdout", "timed_out"),
    [
        (1, "*** Warnings: 1", False),
        (0, "Semantic errors:\n*** Errors: 1", False),
        (0, "Fatal errors while parsing TLA+ spec", False),
        (0, "tla2sany.behavior.AbortException", False),
        (0, "*** Warnings: 1", True),
    ],
)
def test_sany_warning_exception_still_fails_closed(
    exit_code: int,
    stdout: str,
    timed_out: bool,
) -> None:
    result = ProcessResult(
        command=["sany", "APBarrier.tla"],
        exit_code=exit_code,
        stdout=stdout,
        timed_out=timed_out,
        duration_seconds=0.1,
    )

    assert not sany_succeeded(result)
