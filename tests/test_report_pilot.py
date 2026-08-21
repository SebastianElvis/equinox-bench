"""The evaluation summary must settle every denominator with one rule.

Two scripts outside the package used to aggregate the same evaluation, and
they disagreed about the run that reached no score. These tests pin the rule
that `docs/EVALUATION.md` states: a completed attempt that shipped an invalid
package is an eligible failure and stays in the denominator.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tla_agent_bench.evaluator import Check
from tla_agent_bench.report.pilot import (
    failure_signatures,
    check_progress,
    resource_metrics,
    summarize_pilot,
)
from tla_agent_bench.report.runs import (
    export_generation_checkpoint,
    export_saved_records,
    load_records,
)

CHECKS = tuple(check.value for check in Check)


def _record(
    task: str,
    seed: int,
    cohort: str,
    *,
    scored: bool = True,
    failed: tuple[str, ...] = (),
) -> dict[str, Any]:
    checks = {check: check not in failed for check in CHECKS}
    return {
        "model": "agent-a",
        "task": task,
        "seed": seed,
        "cohort": cohort,
        "termination": "completed",
        "scored": scored,
        "passed": scored and not failed,
        "checks": checks if scored else {},
    }


def _saved_records(tmp_path: Path, records: list[dict[str, Any]]) -> Path:
    path = tmp_path / "evaluation-runs.json"
    path.write_text(json.dumps({"runs": records}), encoding="utf-8")
    return path


def test_a_run_that_reached_no_score_stays_in_the_denominator(tmp_path: Path) -> None:
    path = _saved_records(
        tmp_path,
        [
            _record("alpha", 1, "refinement"),
            _record("alpha", 2, "refinement", scored=False),
            _record("beta", 1, "refinement", failed=("extra_behavior",)),
        ],
    )
    summary = summarize_pilot(path, bootstrap_replicates=200)
    assert summary["generated_runs"] == 3
    assert summary["eligible_runs"] == 3
    assert summary["runs_that_reached_a_score"] == 2
    assert summary["overall"] == {
        **summary["overall"],
        "passed": 1,
        "eligible": 3,
    }
    assert summary["by_task"]["alpha"]["eligible"] == 2
    assert summary["by_task"]["alpha"]["passed"] == 1


def _three_seed_records(
    task: str, passes: int, *, model: str = "agent-a"
) -> list[dict[str, Any]]:
    """Make one complete attempt group whose first `passes` runs pass."""

    records = []
    for seed in (1, 2, 3):
        record = _record(task, seed, "refinement")
        record["model"] = model
        if seed > passes:
            record["passed"] = False
            record["checks"] = {
                check: check != "extra_behavior" for check in CHECKS
            }
        records.append(record)
    return records


def test_pass_at_three_counts_a_task_that_passed_at_least_once(
    tmp_path: Path,
) -> None:
    """Three attempts of one task make one group, and one pass solves it."""

    path = _saved_records(
        tmp_path,
        [
            *_three_seed_records("alpha", 1),
            *_three_seed_records("beta", 0),
            *_three_seed_records("gamma", 3),
        ],
    )
    summary = summarize_pilot(path, bootstrap_replicates=200)
    measure = summary["overall"]["pass_at_k"]
    assert measure["k"] == 3
    assert measure["complete_groups"] == 3
    assert measure["incomplete_groups"] == 0
    assert measure["solved_groups"] == 2
    assert measure["pass_at_k"] == pytest.approx(2 / 3)
    assert summary["by_task"]["alpha"]["pass_at_k"] == 1.0
    assert summary["by_task"]["beta"]["pass_at_k"] == 0.0

    # The attempt rate stays available, and it differs from pass@3.
    assert summary["overall"]["passed"] == 4
    assert summary["overall"]["eligible"] == 9


def test_an_incomplete_attempt_group_reaches_no_pass_at_three(
    tmp_path: Path,
) -> None:
    """A task with fewer than three seeds is counted apart, not dropped."""

    records = _three_seed_records("alpha", 1)[:2]
    path = _saved_records(tmp_path, [*records, *_three_seed_records("beta", 2)])
    summary = summarize_pilot(path, bootstrap_replicates=200)
    measure = summary["overall"]["pass_at_k"]
    assert measure["complete_groups"] == 1
    assert measure["incomplete_groups"] == 1
    assert measure["pass_at_k"] == 1.0
    assert summary["by_task"]["alpha"]["pass_at_k"] is None


def test_pass_at_three_separates_two_configurations_of_one_task(
    tmp_path: Path,
) -> None:
    """One configuration and one task make one group, so a task can hold two."""

    path = _saved_records(
        tmp_path,
        [
            *_three_seed_records("alpha", 1, model="agent-a"),
            *_three_seed_records("alpha", 0, model="agent-b"),
        ],
    )
    summary = summarize_pilot(path, bootstrap_replicates=200)
    assert summary["overall"]["pass_at_k"]["complete_groups"] == 2
    assert summary["overall"]["pass_at_k"]["pass_at_k"] == pytest.approx(0.5)
    assert summary["by_agent"]["agent-a"]["pass_at_k"]["pass_at_k"] == 1.0
    assert summary["by_agent"]["agent-b"]["pass_at_k"]["pass_at_k"] == 0.0


def test_pass_at_twenty_uses_a_separate_complete_attempt_group(
    tmp_path: Path,
) -> None:
    records = []
    for task, passing_seed in (("alpha", 20), ("beta", None)):
        for seed in range(1, 21):
            record = _record(task, seed, "rq3")
            if seed != passing_seed:
                record["passed"] = False
                record["checks"] = {
                    check: check != "extra_behavior" for check in CHECKS
                }
            records.append(record)

    summary = summarize_pilot(
        _saved_records(tmp_path, records),
        k=20,
        bootstrap_replicates=200,
    )

    measure = summary["overall"]["pass_at_k"]
    assert measure["k"] == 20
    assert measure["complete_groups"] == 2
    assert measure["incomplete_groups"] == 0
    assert measure["solved_groups"] == 1
    assert measure["pass_at_k"] == 0.5


def test_the_saved_record_and_directory_paths_agree(tmp_path: Path) -> None:
    """One eligibility rule serves both record shapes."""

    records = [
        _record("alpha", 1, "refinement"),
        _record("alpha", 2, "refinement", scored=False),
    ]
    saved = load_records(_saved_records(tmp_path, records))

    root = tmp_path / "runs"
    for index, record in enumerate(records):
        directory = root / str(index)
        directory.mkdir(parents=True)
        payload = {
            "agent": record["model"],
            "model": record["model"],
            "task_id": record["task"],
            "run_seed": record["seed"],
            "cohort": record["cohort"],
            "termination_reason": "completed",
            "exit_code": 0,
            "agent_completed": True,
            "usage_verified": True,
            "budget_compliant": True,
            "submission_valid": record["scored"],
            "score": (
                {"passed": record["passed"], "checks": record["checks"]}
                if record["scored"]
                else None
            ),
        }
        (directory / "run.json").write_text(json.dumps(payload), encoding="utf-8")
    from_directory = load_records(root)

    assert [run["eligible_for_official_score"] for run in saved] == [True, True]
    assert [run["eligible_for_official_score"] for run in from_directory] == [True, True]
    assert [run["official_pass"] for run in saved] == [
        run["official_pass"] for run in from_directory
    ]


def test_current_redacted_check_list_reaches_the_aggregate(tmp_path: Path) -> None:
    """The official evaluator stores a list, not the archived mapping."""

    root = tmp_path / "runs"
    run = root / "alpha"
    run.mkdir(parents=True)
    payload = {
        "agent": "codex",
        "model": "agent-a",
        "task_id": "alpha",
        "run_seed": 1,
        "termination_reason": "completed",
        "exit_code": 0,
        "agent_completed": True,
        "usage_verified": True,
        "budget_compliant": True,
        "submission_valid": True,
        "official_pass": False,
        "score": {
            "passed": False,
            "checks": [
                {
                    "check": check,
                    "passed": check != "extra_behavior",
                    "verdict": (
                        "pass" if check != "extra_behavior" else "fail"
                    ),
                }
                for check in CHECKS
            ],
        },
    }
    (run / "run.json").write_text(json.dumps(payload), encoding="utf-8")

    summary = summarize_pilot(root, bootstrap_replicates=20)

    assert summary["runs_that_reached_a_score"] == 1
    assert summary["check_rejections"]["extra_behavior"] == 1
    assert summary["failure_signatures"] == {"extra_behavior": 1}
    assert summary["by_agent"]["agent-a"]["check_rejections"][
        "extra_behavior"
    ] == 1
    assert summary["by_agent"]["agent-a"]["failure_signatures"] == {
        "extra_behavior": 1
    }


def test_current_saved_record_fields_reach_the_shared_reader(tmp_path: Path) -> None:
    path = _saved_records(
        tmp_path,
        [
            {
                "model": "agent-a",
                "task": "alpha",
                "seed": 1,
                "termination": "completed",
                "submission_valid": True,
                "official_pass": True,
                "budget_compliant": True,
                "tokens_used": 1234,
                "evaluator_error": None,
                "checks": {check: "pass" for check in CHECKS},
            }
        ],
    )

    [run] = load_records(path)

    assert run["eligible_for_official_score"] is True
    assert run["official_pass"] is True
    assert run["submission_valid"] is True
    assert run["tokens_used"] == 1234
    assert all(run["score"]["checks"].values())


def test_shared_reader_recomputes_current_budget_compliance(
    tmp_path: Path,
) -> None:
    path = _saved_records(
        tmp_path,
        [
            {
                "model": "agent-a",
                "task": "alpha",
                "seed": 1,
                "termination": "completed",
                "submission_valid": True,
                "official_pass": True,
                "budget_compliant": True,
                "tokens_used": 250_001,
                "tool_calls": 2,
                "duration_seconds": 3,
                "limits": {},
                "checks": {check: "pass" for check in CHECKS},
            }
        ],
    )

    [run] = load_records(path)

    assert run["eligible_for_official_score"] is True
    assert run["budget_compliant"] is False
    assert run["official_pass"] is False


def test_a_run_with_no_check_result_passes_no_check() -> None:
    """The package check is the first stage, so a rejected package clears none."""

    runs = load_records_from([_record("alpha", 1, "refinement", scored=False)])
    progress = check_progress(runs)
    assert [stage["survivors"] for stage in progress] == [0] * len(CHECKS)
    assert progress[0]["eligible"] == 1


def test_a_failure_signature_reports_every_check_that_rejected_the_run() -> None:
    runs = load_records_from(
        [
            _record("alpha", 1, "refinement"),
            _record(
                "alpha",
                2,
                "refinement",
                failed=("required_behavior", "extra_behavior"),
            ),
            _record("beta", 1, "refinement", failed=("extra_behavior",)),
        ]
    )
    assert failure_signatures(runs) == {
        "passed every check": 1,
        "required_behavior, extra_behavior": 1,
        "extra_behavior": 1,
    }


def test_a_single_task_reports_no_task_clustered_interval(tmp_path: Path) -> None:
    """A bootstrap over one task resamples that task and measures nothing."""

    path = _saved_records(
        tmp_path, [_record("alpha", seed, "refinement") for seed in (1, 2, 3)]
    )
    summary = summarize_pilot(path, bootstrap_replicates=200)
    assert summary["by_cohort"]["refinement"]["pass_at_k"]["task_cluster_95_ci"] is None


def test_a_record_file_without_a_runs_list_is_an_error(tmp_path: Path) -> None:
    path = tmp_path / "broken.json"
    path.write_text(json.dumps({"generated": 3}), encoding="utf-8")
    with pytest.raises(ValueError, match="runs"):
        summarize_pilot(path)


def test_resource_metrics_charge_failed_runs_for_their_tokens() -> None:
    runs = [
        {
            "official_pass": True,
            "tokens_used": 100,
            "duration_seconds": 10,
            "budget_compliant": True,
        },
        {
            "official_pass": False,
            "tokens_used": 300,
            "duration_seconds": 30,
            "budget_compliant": False,
        },
    ]

    metrics = resource_metrics(runs)

    assert metrics["total_tokens"] == 400
    assert metrics["successful_runs_per_million_tokens"] == 2500
    assert metrics["successful_run_tokens"]["median"] == 100
    assert metrics["failed_run_tokens"]["median"] == 300
    assert metrics["total_duration_seconds"] == 40
    assert metrics["budget_noncompliant_runs"] == 1


def test_public_export_is_sorted_and_redacts_error_details(tmp_path: Path) -> None:
    roots = []
    for model, task, seed in (
        ("model-b", "beta", 2),
        ("model-a", "alpha", 1),
    ):
        root = tmp_path / model
        run = root / f"{task}-{seed}"
        run.mkdir(parents=True)
        payload = {
            "run_id": f"{task}-{seed}",
            "agent": "codex",
            "model": model,
            "task_id": task,
            "run_seed": seed,
            "termination_reason": "completed",
            "exit_code": 0,
            "agent_completed": True,
            "usage_verified": True,
            "budget_compliant": True,
            "submission_valid": False,
            "official_pass": False,
            "submission_error": f"/private/path/{task}/Solution.tla failed",
            "evaluator_error": None,
            "score": None,
        }
        (run / "run.json").write_text(json.dumps(payload), encoding="utf-8")
        roots.append(root)

    output = tmp_path / "public.json"
    exported = export_saved_records(roots, output)

    assert exported["run_count"] == 2
    assert [run["model"] for run in exported["runs"]] == [
        "model-a",
        "model-b",
    ]
    assert {
        run["submission_error"] for run in exported["runs"]
    } == {"submission validation error"}
    assert "/private/path" not in output.read_text(encoding="utf-8")


def test_public_export_refuses_generation_only_records(tmp_path: Path) -> None:
    run = tmp_path / "runs" / "alpha"
    run.mkdir(parents=True)
    (run / "run.json").write_text(
        json.dumps(
            {
                "run_id": "alpha",
                "agent": "codex",
                "model": "model-a",
                "task_id": "alpha",
                "run_seed": 1,
                "termination_reason": "completed",
                "exit_code": 0,
                "agent_completed": True,
                "usage_verified": True,
                "budget_compliant": True,
                "submission_valid": True,
                "official_pass": False,
                "submission_error": None,
                "evaluator_error": None,
                "score": None,
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="generation-only"):
        export_saved_records([tmp_path / "runs"], tmp_path / "public.json")


def test_generation_checkpoint_keeps_safe_generation_evidence(
    tmp_path: Path,
) -> None:
    run = tmp_path / "runs" / "alpha"
    run.mkdir(parents=True)
    private_path = "/private/work/SecretProbe.tla"
    (run / "run.json").write_text(
        json.dumps(
            {
                "run_id": "alpha",
                "agent": "codex",
                "model": "model-a",
                "task_id": "alpha",
                "run_seed": 1,
                "termination_reason": "completed",
                "exit_code": 0,
                "agent_completed": True,
                "usage_verified": True,
                "budget_compliant": True,
                "submission_valid": False,
                "eligible_for_official_score": True,
                "submission_error": f"undeclared files: {private_path}",
                "tokens_used": 123,
                "tool_calls": 4,
                "duration_seconds": 5.5,
                "event_log": private_path,
                "workspace": "/private/work",
                "stderr_log": "/private/stderr.log",
                "score": None,
            }
        ),
        encoding="utf-8",
    )

    payload = export_generation_checkpoint([tmp_path / "runs"])

    assert payload["run_count"] == 1
    assert payload["eligible_run_count"] == 1
    [record] = payload["records"]
    assert record["tokens_used"] == 123
    assert record["tool_calls"] == 4
    assert record["duration_seconds"] == 5.5
    assert record["submission_error"] == "submission validation error"
    encoded = json.dumps(payload)
    assert private_path not in encoded
    assert "event_log" not in encoded
    assert "workspace" not in encoded
    assert '"score":' not in encoded


def test_generation_checkpoint_keeps_evaluator_exclusion_eligible(
    tmp_path: Path,
) -> None:
    run = tmp_path / "runs" / "alpha"
    run.mkdir(parents=True)
    (run / "run.json").write_text(
        json.dumps(
            {
                "agent": "codex",
                "model": "model-a",
                "task_id": "alpha",
                "run_seed": 1,
                "termination_reason": "completed",
                "exit_code": 0,
                "agent_completed": True,
                "usage_verified": True,
                "budget_compliant": True,
                "submission_valid": True,
                "eligible_for_official_score": False,
                "evaluator_error": "required_behavior",
                "tokens_used": 123,
                "tool_calls": 4,
                "duration_seconds": 5.5,
            }
        ),
        encoding="utf-8",
    )

    payload = export_generation_checkpoint([tmp_path / "runs"])

    assert payload["eligible_run_count"] == 1
    assert payload["records"][0]["eligible_for_official_score"] is True


def test_public_export_keeps_scoring_digests(tmp_path: Path) -> None:
    run = tmp_path / "runs" / "alpha"
    run.mkdir(parents=True)
    (run / "run.json").write_text(
        json.dumps(
            {
                "run_id": "alpha",
                "agent": "codex",
                "model": "model-a",
                "task_id": "alpha",
                "run_seed": 1,
                "termination_reason": "completed",
                "exit_code": 0,
                "agent_completed": True,
                "usage_verified": True,
                "budget_compliant": True,
                "submission_valid": True,
                "official_pass": True,
                "submission_error": None,
                "evaluator_error": None,
                "score": {
                    "passed": True,
                    "checks": dict.fromkeys(CHECKS, True),
                    "task_digest": "sha256:task",
                    "submission_digest": "sha256:submission",
                    "evaluator_version": "sha256:evaluator",
                },
                "evaluator_image": (
                    "tla-agent-bench:local@sha256:" + "a" * 64
                ),
            }
        ),
        encoding="utf-8",
    )

    exported = export_saved_records(
        [tmp_path / "runs"], tmp_path / "public.json"
    )

    [record] = exported["runs"]
    assert record["task_digest"] == "sha256:task"
    assert record["submission_digest"] == "sha256:submission"
    assert record["evaluator_version"] == "sha256:evaluator"
    assert record["evaluator_image"] == (
        "tla-agent-bench:local@sha256:" + "a" * 64
    )


def load_records_from(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalize records in memory, through the same reader the CLI uses."""

    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "evaluation-runs.json"
        path.write_text(json.dumps({"runs": records}), encoding="utf-8")
        return load_records(path)
