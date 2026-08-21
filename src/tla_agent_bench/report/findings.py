"""Relate evaluation outcomes to source-grounded task features.

The standard summary reads run records only. This analysis also reads the
versioned task packages. Use it to test whether the task mix explains a
headline rate.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable

from ..evaluator import Check
from ..interface import declared_interface
from ..io import load_model
from ..models import TaskSpec
from ..task_package import TASK_MANIFEST
from .runs import load_records, normalize_check_verdicts


CHECK_ORDER = tuple(check.value for check in Check)


def _passed(run: dict[str, Any]) -> bool:
    return bool(run.get("official_pass"))


def _rate(runs: list[dict[str, Any]]) -> dict[str, Any]:
    passed = sum(_passed(run) for run in runs)
    per_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for run in runs:
        per_task[str(run["task_id"])].append(run)
    # One task counts as solved when any of its attempts passes. That is the
    # reported measure, so every split here states it and nothing else.
    pass_at_k_rate = (
        sum(
            any(_passed(run) for run in task_runs)
            for task_runs in per_task.values()
        )
        / len(per_task)
        if per_task
        else None
    )
    return {
        "tasks": len({str(run["task_id"]) for run in runs}),
        "passed": passed,
        "eligible": len(runs),
        "pass_at_k": pass_at_k_rate,
    }


def _effectiveness_efficiency(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Return score and token accounting for one declared run cohort."""

    result = _rate(runs)
    tokens = [
        float(run["tokens_used"])
        for run in runs
        if isinstance(run.get("tokens_used"), (int, float))
        and not isinstance(run.get("tokens_used"), bool)
    ]
    total_tokens = sum(tokens) if len(tokens) == len(runs) else None
    result.update(
        {
            "recorded_token_runs": len(tokens),
            "total_tokens": total_tokens,
            "successful_runs_per_million_tokens": (
                1_000_000 * int(result["passed"]) / total_tokens
                if total_tokens
                else None
            ),
        }
    )
    return result


def _failure_signature(run: dict[str, Any]) -> str:
    """Name the exact public check set that rejects one run."""

    score = run.get("score")
    if not isinstance(score, dict):
        return "no_check_reached"
    checks = normalize_check_verdicts(score.get("checks"))
    if not checks:
        return (
            "passed_every_check"
            if run.get("official_pass") is True
            else "no_check_reached"
        )
    failed = [name for name in CHECK_ORDER if not checks.get(name, False)]
    return "__".join(failed) if failed else "passed_every_check"


def _failure_signatures(runs: list[dict[str, Any]]) -> dict[str, int]:
    return dict(
        sorted(Counter(_failure_signature(run) for run in runs).items())
    )


def _feature_record(task_root: Path) -> dict[str, Any]:
    task = load_model(task_root / TASK_MANIFEST, TaskSpec)
    interface = declared_interface(task_root)
    if interface is None:
        raise ValueError(f"task declares no observable interface: {task.task_id}")
    repository = str(task.source_record.repository).rstrip("/")
    return {
        "task_id": task.task_id,
        "domain": task.domain.value,
        "category": task.category.value,
        "canonical_example": repository == "https://github.com/tlaplus/Examples",
        "observable_variables": len(interface.variables),
        "observable_actions": len(interface.actions),
        "required_operators": len(interface.operators),
    }


def _group_rate(
    runs: list[dict[str, Any]],
    features: dict[str, dict[str, Any]],
    groups: dict[str, Callable[[dict[str, Any]], bool]],
) -> dict[str, dict[str, Any]]:
    return {
        name: _rate(
            [
                run
                for run in runs
                if predicate(features[str(run["task_id"])])
            ]
        )
        for name, predicate in groups.items()
    }


def _repeated_run_stability(
    runs: list[dict[str, Any]],
    *,
    expected_attempts: int,
    expected_groups: set[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    """Summarize complete model-task groups without imputing missing runs."""

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for run in runs:
        grouped[(str(run.get("model")), str(run["task_id"]))].append(run)
    groups = expected_groups if expected_groups is not None else set(grouped)
    complete = [
        grouped.get(identity, [])
        for identity in groups
        if len(grouped.get(identity, [])) == expected_attempts
        and len(
            {
                int(run.get("run_seed") or 0)
                for run in grouped.get(identity, [])
            }
        )
        == expected_attempts
    ]
    pass_counts = [sum(_passed(run) for run in values) for values in complete]
    at_least_one = sum(count > 0 for count in pass_counts)
    return {
        "expected_attempts": expected_attempts,
        "model_task_pairs": len(groups),
        "complete_model_task_pairs": len(complete),
        "incomplete_model_task_pairs": len(groups) - len(complete),
        "all_pass": sum(count == expected_attempts for count in pass_counts),
        "all_fail": sum(count == 0 for count in pass_counts),
        "mixed": sum(0 < count < expected_attempts for count in pass_counts),
        "at_least_one_pass": at_least_one,
        "pass_at_3": (
            at_least_one / len(complete)
            if expected_attempts == 3 and complete
            else None
        ),
    }


def analyze_findings(
    source: Path,
    task_root: Path,
    *,
    expected_attempts: int = 3,
) -> dict[str, Any]:
    """Report task-mix and complexity observations for one evaluation."""

    if expected_attempts < 1:
        raise ValueError("expected attempts must be at least one")

    records = load_records(source)
    runs = [
        run for run in records if run.get("eligible_for_official_score")
    ]
    task_ids = sorted({str(run["task_id"]) for run in records})
    features = {
        task_id: _feature_record(task_root / task_id) for task_id in task_ids
    }

    per_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for run in runs:
        per_task[str(run["task_id"])].append(run)
    task_rates = {
        task_id: sum(_passed(run) for run in task_runs) / len(task_runs)
        for task_id, task_runs in per_task.items()
    }
    models = sorted({str(run.get("model")) for run in records})
    task_outcomes = {
        task_id: {
            **features[task_id],
            **_rate(per_task.get(task_id, [])),
            "failure_signatures": _failure_signatures(
                per_task.get(task_id, [])
            ),
            "by_model": {
                model: {
                    **_rate(
                        [
                            run
                            for run in per_task.get(task_id, [])
                            if str(run.get("model")) == model
                        ]
                    ),
                    "failure_signatures": _failure_signatures(
                        [
                            run
                            for run in per_task.get(task_id, [])
                            if str(run.get("model")) == model
                        ]
                    ),
                }
                for model in models
            },
        }
        for task_id in task_ids
    }

    source_exposure = _group_rate(
        runs,
        features,
        {
            "canonical_example": lambda item: item["canonical_example"],
            "other_public_source": lambda item: not item["canonical_example"],
        },
    )
    by_model_source_exposure = {
        model: _group_rate(
            [
                run
                for run in runs
                if str(run.get("model")) == model
            ],
            features,
            {
                "canonical_example": lambda item: item[
                    "canonical_example"
                ],
                "other_public_source": lambda item: not item[
                    "canonical_example"
                ],
            },
        )
        for model in models
    }
    noncanonical_runs = [
        run
        for run in runs
        if not features[str(run["task_id"])]["canonical_example"]
    ]
    return {
        "source": str(source),
        "task_root": str(task_root),
        "eligible_runs": len(runs),
        "planned_runs": len(records),
        "evaluator_infrastructure_errors": len(records) - len(runs),
        "task_count": len(task_ids),
        "eligible_task_count": len(per_task),
        "pass_at_k": (
            sum(rate > 0.0 for rate in task_rates.values()) / len(task_rates)
            if task_rates
            else None
        ),
        "outcome_concentration": {
            "always_pass": sum(rate == 1.0 for rate in task_rates.values()),
            "never_pass": sum(rate == 0.0 for rate in task_rates.values()),
            "mixed": sum(0.0 < rate < 1.0 for rate in task_rates.values()),
        },
        "primary_noncanonical_pass_at_k": source_exposure[
            "other_public_source"
        ]["pass_at_k"],
        "primary_noncanonical_effectiveness_efficiency": {
            "overall": _effectiveness_efficiency(noncanonical_runs),
            "by_model": {
                model: _effectiveness_efficiency(
                    [
                        run
                        for run in noncanonical_runs
                        if str(run.get("model")) == model
                    ]
                )
                for model in models
            },
        },
        "all_task_effectiveness_efficiency": {
            "overall": _effectiveness_efficiency(runs),
            "by_model": {
                model: _effectiveness_efficiency(
                    [
                        run
                        for run in runs
                        if str(run.get("model")) == model
                    ]
                )
                for model in models
            },
        },
        "failure_signatures": _failure_signatures(runs),
        "failure_signatures_by_model": {
            model: _failure_signatures(
                [
                    run
                    for run in runs
                    if str(run.get("model")) == model
                ]
            )
            for model in models
        },
        "task_outcomes": task_outcomes,
        "by_source_exposure": source_exposure,
        "by_model_source_exposure": by_model_source_exposure,
        "by_observable_variables": _group_rate(
            runs,
            features,
            {
                "at_most_four": lambda item: item["observable_variables"] <= 4,
                "at_least_five": lambda item: item["observable_variables"] >= 5,
            },
        ),
        "by_domain": _group_rate(
            runs,
            features,
            {
                "concurrent": lambda item: item["domain"] == "concurrent",
                "distributed": lambda item: item["domain"] == "distributed",
            },
        ),
        "noncanonical_by_domain": _group_rate(
            runs,
            features,
            {
                "concurrent": lambda item: (
                    not item["canonical_example"]
                    and item["domain"] == "concurrent"
                ),
                "distributed": lambda item: (
                    not item["canonical_example"]
                    and item["domain"] == "distributed"
                ),
            },
        ),
        "repeated_run_stability": _repeated_run_stability(
            runs,
            expected_attempts=expected_attempts,
            expected_groups={
                (str(run.get("model")), str(run["task_id"]))
                for run in records
            },
        ),
        "repeated_run_stability_by_model": {
            model: _repeated_run_stability(
                [
                    run
                    for run in runs
                    if str(run.get("model")) == model
                ],
                expected_attempts=expected_attempts,
                expected_groups={
                    (model, str(run["task_id"]))
                    for run in records
                    if str(run.get("model")) == model
                },
            )
            for model in models
        },
        "task_features": [features[task_id] for task_id in task_ids],
    }
