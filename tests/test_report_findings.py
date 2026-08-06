from __future__ import annotations

import json
from pathlib import Path

import yaml

from tla_agent_bench.report.findings import analyze_findings


def _task(
    root: Path,
    task_id: str,
    *,
    repository: str,
    domain: str,
    variables: list[str],
) -> None:
    task = root / task_id
    task.mkdir()
    (task / "hidden-eval-data").mkdir()
    (task / "task-input").mkdir()
    (task / "hidden-eval-data/manifest.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": "1.0",
                "task_id": task_id,
                "prompt_version": "1.0",
                "split": "unassigned",
                "domain": domain,
                "category": (
                    "consensus_smr"
                    if domain == "distributed"
                    else "mutual_exclusion_locks"
                ),
                "source_record": {
                    "source_id": "source",
                    "lineage": task_id,
                    "repository": repository,
                    "commit": "0" * 40,
                    "root": "Spec.tla",
                    "configs": [],
                    "documents": ["README.md"],
                    "module_search_paths": [],
                    "license": {
                        "identifier": "MIT",
                        "url": "https://example.com/license",
                        "source_path": "LICENSE",
                    },
                },
                "local_files": [
                    {
                        "role": "root",
                        "source_path": "Spec.tla",
                        "local_path": "upstream/Spec.tla",
                        "sha256": "0" * 64,
                    },
                    {
                        "role": "document",
                        "source_path": "README.md",
                        "local_path": "upstream/README.md",
                        "sha256": "1" * 64,
                    },
                    {
                        "role": "license",
                        "source_path": "LICENSE",
                        "local_path": "upstream/LICENSE",
                        "sha256": "2" * 64,
                    },
                ],
                "configurations": [],
                "curator_status": "prompt_ready",
                "dataset_properties": {},
            }
        ),
        encoding="utf-8",
    )
    (task / "task-input/interface.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": "1.0",
                "task_id": task_id,
                "interface": {
                    "constants": [],
                    "variables": variables,
                    "actions": [],
                    "operators": ["Init", "Next"],
                },
            }
        ),
        encoding="utf-8",
    )


def test_findings_separate_task_mix_from_the_pooled_rate(tmp_path: Path) -> None:
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    _task(
        tasks,
        "canonical",
        repository="https://github.com/tlaplus/Examples",
        domain="distributed",
        variables=["state"],
    )
    _task(
        tasks,
        "other",
        repository="https://example.com/other",
        domain="concurrent",
        variables=["a", "b", "c", "d", "e"],
    )
    records = {
        "runs": [
            {
                "model": "agent",
                "task": "canonical",
                "seed": 1,
                "termination": "completed",
                "scored": True,
                "passed": True,
                "tokens_used": 100,
                "checks": {},
            },
            {
                "model": "agent",
                "task": "canonical",
                "seed": 2,
                "termination": "completed",
                "scored": True,
                "passed": True,
                "tokens_used": 200,
                "checks": {},
            },
            {
                "model": "agent",
                "task": "other",
                "seed": 1,
                "termination": "completed",
                "scored": True,
                "passed": False,
                "tokens_used": 300,
                "checks": {},
            },
        ]
    }
    record_path = tmp_path / "runs.json"
    record_path.write_text(json.dumps(records), encoding="utf-8")

    result = analyze_findings(record_path, tasks)

    assert result["task_macro_rate"] == 0.5
    assert result["by_source_exposure"]["canonical_example"]["rate"] == 1.0
    assert result["by_source_exposure"]["other_public_source"]["rate"] == 0.0
    assert result["primary_noncanonical_task_macro_rate"] == 0.0
    assert result["primary_noncanonical_effectiveness_efficiency"] == {
        "overall": {
            "tasks": 1,
            "passed": 0,
            "eligible": 1,
            "rate": 0.0,
            "task_macro_rate": 0.0,
            "recorded_token_runs": 1,
            "total_tokens": 300.0,
            "successful_runs_per_million_tokens": 0.0,
        },
        "by_model": {
            "agent": {
                "tasks": 1,
                "passed": 0,
                "eligible": 1,
                "rate": 0.0,
                "task_macro_rate": 0.0,
                "recorded_token_runs": 1,
                "total_tokens": 300.0,
                "successful_runs_per_million_tokens": 0.0,
            }
        },
    }
    assert result["all_task_effectiveness_efficiency"] == {
        "overall": {
            "tasks": 2,
            "passed": 2,
            "eligible": 3,
            "rate": 2 / 3,
            "task_macro_rate": 0.5,
            "recorded_token_runs": 3,
            "total_tokens": 600.0,
            "successful_runs_per_million_tokens": 1_000_000 * 2 / 600,
        },
        "by_model": {
            "agent": {
                "tasks": 2,
                "passed": 2,
                "eligible": 3,
                "rate": 2 / 3,
                "task_macro_rate": 0.5,
                "recorded_token_runs": 3,
                "total_tokens": 600.0,
                "successful_runs_per_million_tokens": 1_000_000 * 2 / 600,
            }
        },
    }
    assert result["by_model_source_exposure"]["agent"][
        "other_public_source"
    ]["task_macro_rate"] == 0.0
    assert result["by_observable_variables"]["at_most_four"]["passed"] == 2
    assert result["by_observable_variables"]["at_least_five"]["passed"] == 0
    assert result["failure_signatures"] == {
        "no_check_reached": 1,
        "passed_every_check": 2,
    }
    assert result["failure_signatures_by_model"] == {
        "agent": {
            "no_check_reached": 1,
            "passed_every_check": 2,
        }
    }
    assert result["task_outcomes"]["canonical"]["passed"] == 2
    assert result["task_outcomes"]["canonical"]["by_model"]["agent"] == {
        "tasks": 1,
        "passed": 2,
        "eligible": 2,
        "rate": 1.0,
        "task_macro_rate": 1.0,
        "failure_signatures": {"passed_every_check": 2},
    }


def test_findings_report_observed_pass_at_three(tmp_path: Path) -> None:
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    _task(
        tasks,
        "alpha",
        repository="https://example.com/alpha",
        domain="concurrent",
        variables=["state"],
    )
    records = {
        "runs": [
            {
                "model": model,
                "task": "alpha",
                "seed": seed,
                "termination": "completed",
                "scored": True,
                "passed": passed,
                "checks": {},
            }
            for model, outcomes in (
                ("always", (True, True, True)),
                ("sometimes", (False, True, False)),
                ("never", (False, False, False)),
            )
            for seed, passed in enumerate(outcomes, start=1)
        ]
    }
    record_path = tmp_path / "runs.json"
    record_path.write_text(json.dumps(records), encoding="utf-8")

    stability = analyze_findings(record_path, tasks)[
        "repeated_run_stability"
    ]

    assert stability == {
        "expected_attempts": 3,
        "model_task_pairs": 3,
        "complete_model_task_pairs": 3,
        "incomplete_model_task_pairs": 0,
        "all_pass": 1,
        "all_fail": 1,
        "mixed": 1,
        "at_least_one_pass": 2,
        "pass_at_3": 2 / 3,
    }
    by_model = analyze_findings(record_path, tasks)[
        "repeated_run_stability_by_model"
    ]
    assert by_model["always"]["pass_at_3"] == 1.0
    assert by_model["sometimes"]["mixed"] == 1
    assert by_model["never"]["pass_at_3"] == 0.0


def test_findings_support_one_planned_attempt(tmp_path: Path) -> None:
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    _task(
        tasks,
        "alpha",
        repository="https://example.com/alpha",
        domain="concurrent",
        variables=["state"],
    )
    records = {
        "runs": [
            {
                "model": "agent",
                "task": "alpha",
                "seed": 1,
                "termination": "completed",
                "scored": True,
                "passed": True,
                "checks": {},
            }
        ]
    }
    record_path = tmp_path / "runs.json"
    record_path.write_text(json.dumps(records), encoding="utf-8")

    stability = analyze_findings(
        record_path,
        tasks,
        expected_attempts=1,
    )["repeated_run_stability"]

    assert stability == {
        "expected_attempts": 1,
        "model_task_pairs": 1,
        "complete_model_task_pairs": 1,
        "incomplete_model_task_pairs": 0,
        "all_pass": 1,
        "all_fail": 0,
        "mixed": 0,
        "at_least_one_pass": 1,
        "pass_at_3": None,
    }


def test_findings_keep_public_failure_directions_by_task(
    tmp_path: Path,
) -> None:
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    _task(
        tasks,
        "alpha",
        repository="https://example.com/alpha",
        domain="concurrent",
        variables=["state"],
    )
    records = {
        "runs": [
            {
                "model": "agent",
                "task": "alpha",
                "seed": 1,
                "termination": "completed",
                "scored": True,
                "passed": False,
                "checks": {
                    "package_build": "pass",
                    "execution": "pass",
                    "multiple_state": "pass",
                    "required_behavior": "pass",
                    "extra_behavior": "fail",
                },
            },
            {
                "model": "agent",
                "task": "alpha",
                "seed": 2,
                "termination": "completed",
                "scored": False,
                "passed": False,
                "submission_error": "submission validation error",
                "checks": {},
            },
        ]
    }
    record_path = tmp_path / "runs.json"
    record_path.write_text(json.dumps(records), encoding="utf-8")

    result = analyze_findings(record_path, tasks)

    assert result["failure_signatures"] == {
        "extra_behavior": 1,
        "no_check_reached": 1,
    }
    assert result["task_outcomes"]["alpha"]["failure_signatures"] == {
        "extra_behavior": 1,
        "no_check_reached": 1,
    }
