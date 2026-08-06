from __future__ import annotations

from pathlib import Path
from typing import Any

from data_analysis.structure import (
    GROUPS,
    analyze_candidate_structure,
    module_structure,
)


MODULE = """---- MODULE Solution ----
EXTENDS Naturals

VARIABLES
  queue,
  pending,
  seen

vars == << queue, pending, seen >>

(* A comment that names Next and a phantom \\/ disjunct. *)
Init == queue = << >> /\\ pending = {} /\\ seen = 0

Send == /\\ queue' = Append(queue, 1)
        /\\ UNCHANGED << pending, seen >>

Recv == queue' = Tail(queue)

Next == \\/ Send
        \\/ Recv
====
"""


def _run(
    *,
    model: str,
    task: str = "task-a",
    checks: dict[str, str] | None = None,
    submission_valid: bool = True,
    official_pass: bool = False,
) -> dict[str, Any]:
    return {
        "model": model,
        "task": task,
        "submission_valid": submission_valid,
        "official_pass": official_pass,
        "checks": checks
        or {
            "package_build": "pass",
            "execution": "pass",
            "multiple_state": "pass",
            "required_behavior": "pass",
            "extra_behavior": "pass",
        },
    }


def _submission(model: str, task: str = "task-a") -> dict[str, Any]:
    return {"model": model, "task": task, "files": {"Solution.tla": MODULE}}


def _task_package(root: Path, task: str = "task-a") -> Path:
    package = root / task / "task-input"
    package.mkdir(parents=True)
    (package / "interface.yaml").write_text(
        "schema_version: '1.0'\n"
        f"task_id: {task}\n"
        "interface:\n"
        "  constants: []\n"
        "  variables:\n"
        "  - queue\n"
        "  - pending\n"
        "  actions:\n"
        "  - Send\n"
        "  operators:\n"
        "  - Init\n"
        "  - Next\n",
        encoding="utf-8",
    )
    return root


def test_module_structure_counts_the_declared_shape() -> None:
    counts = module_structure(MODULE, {"queue", "pending"})

    # A comment must not contribute a disjunct or a definition.
    assert counts["declared_variables"] == 3
    assert counts["auxiliary_variables"] == 1
    assert counts["missing_observable_variables"] == 0
    assert counts["definitions"] == 5
    assert counts["action_definitions"] == 2
    assert counts["next_disjuncts"] == 2


def test_module_structure_reports_a_missing_observable_variable() -> None:
    counts = module_structure(MODULE, {"queue", "absent"})

    assert counts["missing_observable_variables"] == 1


def test_analyze_groups_each_run_by_its_first_failed_gate(tmp_path: Path) -> None:
    runs = [
        _run(model="a", official_pass=True),
        _run(model="b", submission_valid=False),
        _run(
            model="c",
            checks={
                "package_build": "pass",
                "execution": "pass",
                "multiple_state": "pass",
                "required_behavior": "fail",
                "extra_behavior": "fail",
            },
        ),
    ]
    payload = analyze_candidate_structure(
        submissions=[_submission(run["model"]) for run in runs],
        runs=runs,
        task_root=_task_package(tmp_path),
    )

    assert payload["measured_runs"] == 3
    assert set(payload["by_group"]) == {
        GROUPS[0],
        GROUPS[4],
        GROUPS[5],
    }
    assert payload["by_group"][GROUPS[5]]["runs_with_auxiliary_state"] == 1


def test_analyze_pairs_the_two_outcomes_inside_one_task(tmp_path: Path) -> None:
    runs = [
        _run(model="a", official_pass=True),
        _run(model="b", official_pass=False),
    ]
    payload = analyze_candidate_structure(
        submissions=[_submission(run["model"]) for run in runs],
        runs=runs,
        task_root=_task_package(tmp_path),
    )
    paired = payload["paired_outcome"]

    # Both candidates carry the same module, so no measure separates them.
    assert paired["tasks"] == 1
    assert paired["measures"]["definitions"]["tied"] == 1
    assert paired["measures"]["definitions"]["failing_larger"] == 0


def test_analyze_skips_a_run_without_a_candidate_module(tmp_path: Path) -> None:
    payload = analyze_candidate_structure(
        submissions=[
            {"model": "a", "task": "task-a", "files": {}},
            _submission("b"),
        ],
        runs=[_run(model="a"), _run(model="b")],
        task_root=_task_package(tmp_path),
    )

    assert payload["measured_runs"] == 1
    assert payload["runs_without_a_candidate_module"] == 1
