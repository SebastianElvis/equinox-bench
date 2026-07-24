from __future__ import annotations

from pathlib import Path

import pytest

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.task_semantic import (
    ObservableSemanticContract,
    extract_constant_config,
)
from tla_agent_bench.io import load_model
from tla_agent_bench.models import ProcessResult
from tla_agent_bench.toolchain import sany_succeeded


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/abstract-thread-barrier"
UPSTREAM = PACKAGE / "upstream/specifications/barriers/APBarrier.tla"
DEPENDENCY = PACKAGE / "upstream/specifications/barriers/Barrier.tla"


def test_abstract_barrier_contract_covers_the_complete_root_state() -> None:
    task, result = validate_intake_task(PACKAGE / "task.yaml")
    contract = load_model(
        PACKAGE / "analysis/semantic-validation/contract.yaml", ObservableSemanticContract
    )

    assert task.task_id == "abstract-thread-barrier"
    assert result["prompt_verified"] is True
    assert contract.upstream_module == "APBarrier"
    assert contract.wrapper_module == "Solution"
    assert contract.constants == ["N"]
    assert contract.variables == ["pc"]
    assert contract.init_operator == "Init"
    assert contract.next_operator == "Next"
    assert contract.upstream_state_constraint is None
    assert contract.wrapper_state_constraint is None


def test_abstract_barrier_scope_is_the_exact_imported_config_assignment() -> None:
    imported = (
        PACKAGE / "upstream/specifications/barriers/APBarrier.cfg"
    ).read_text(encoding="utf-8")
    finite = (PACKAGE / "analysis/semantic-validation/config.cfg").read_text(encoding="utf-8")

    assert extract_constant_config(imported) == finite.strip()
    assert finite.strip() == "CONSTANT N = 6"
    assert "SPECIFICATION" not in finite
    assert "INVARIANT" not in finite


def test_abstract_barrier_gold_wrapper_is_header_rename_only() -> None:
    upstream = UPSTREAM.read_text(encoding="utf-8")
    old_header = (
        "------------------------------- MODULE APBarrier "
        "-------------------------------"
    )
    new_header = (
        "------------------------------- MODULE Solution "
        "--------------------------------"
    )

    assert upstream.count(old_header) == 1
    gold = upstream.replace(old_header, new_header, 1)
    assert gold.count(new_header) == 1
    assert gold.replace(new_header, old_header, 1) == upstream


def test_source_actions_and_properties_remain_dependency_defined() -> None:
    root = UPSTREAM.read_text(encoding="utf-8")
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

    source_check = (PACKAGE / "semantic-source-check.cfg").read_text(
        encoding="utf-8"
    )
    assert extract_constant_config(source_check) == "CONSTANT N = 6"
    assert "SPECIFICATION Spec" in source_check
    assert "INVARIANT TypeOK" in source_check
    assert "PROPERTY BarrierProperty" in source_check


def test_prompt_observable_api_matches_the_source_and_imported_checker() -> None:
    prompt = (PACKAGE / "prompt.md").read_text(encoding="utf-8")

    assert "- Constants: `N`" in prompt
    assert "- Variables: `pc`" in prompt
    assert "`Init, Next, Spec`" in prompt
    assert "`TypeOK, BarrierProperty`" in prompt
    assert "`SPECIFICATION Spec`" in prompt
    assert "`INVARIANT TypeOK`" in prompt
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
        (0, "tla2sany.semantic.AbortException", False),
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
