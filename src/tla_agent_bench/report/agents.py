"""Aggregate the `run.json` records under one result root by agent and model.

A task enters the reported pass@k only after three distinct eligible run seeds
exist. The bootstrap resamples tasks and holds each task's outcome fixed, so
the interval measures task selection. The same verified tasks also produce the
breakdowns that `docs/EVALUATION.md` requires.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from ..models import Category
from .runs import load_run_records
from .statistics import pass_at_k, task_cluster_bootstrap_ci

VERIFIED_SEED_COUNT = 3

#: The group for a task facet that the run record does not state. A record
#: written before the facet existed stays visible instead of leaving the
#: report silently.
UNRECORDED = "unrecorded"


def _verified_tasks(
    runs: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """Group eligible runs by task, and keep only fully seeded tasks."""

    per_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for run in runs:
        per_task[str(run["task_id"])].append(run)
    return {
        task: task_runs
        for task, task_runs in per_task.items()
        if len({int(run["run_seed"]) for run in task_runs}) == VERIFIED_SEED_COUNT
    }


def _facets(run: dict[str, Any]) -> dict[str, str]:
    """Name the breakdown group of one task on each reported facet."""

    category = run.get("category")
    liveness = run.get("has_liveness")
    return {
        "difficulty": str(run.get("difficulty") or UNRECORDED),
        "domain": str(run.get("domain") or UNRECORDED),
        "liveness": (
            UNRECORDED
            if liveness is None
            else ("with_liveness" if liveness else "safety_only")
        ),
        "weak_memory": (
            UNRECORDED if category is None else str(category == Category.WEAK_MEMORY)
        ),
    }


def _task_rates(verified: dict[str, list[dict[str, Any]]]) -> list[float]:
    """Give the pass@k value of every fully seeded task."""

    return [
        pass_at_k(
            sum(bool(run.get("official_pass")) for run in task_runs),
            len(task_runs),
            VERIFIED_SEED_COUNT,
        )
        for task_runs in verified.values()
    ]


def _pass_rates(verified: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """Report pass@k over fully seeded tasks."""

    rates = _task_rates(verified)
    return {
        "verified_three_run_tasks": len(verified),
        "pass_at_k": (sum(rates) / len(rates) if rates else None),
    }


def _breakdowns(
    verified: dict[str, list[dict[str, Any]]],
) -> dict[str, dict[str, Any]]:
    """Split the verified tasks by each facet and report the same rates.

    All runs of one task carry the same facets, so the first run names them.
    """

    groups: dict[str, dict[str, dict[str, list[dict[str, Any]]]]] = defaultdict(
        lambda: defaultdict(dict)
    )
    for task, task_runs in verified.items():
        for facet, value in _facets(task_runs[0]).items():
            groups[facet][value][task] = task_runs
    return {
        facet: {value: _pass_rates(tasks) for value, tasks in sorted(values.items())}
        for facet, values in sorted(groups.items())
    }


def summarize_agent_runs(
    root: Path, bootstrap_replicates: int = 10_000
) -> dict[str, Any]:
    runs = load_run_records(root)
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for run in runs:
        grouped[(str(run.get("agent")), str(run.get("model")))].append(run)

    summaries: dict[str, Any] = {}
    for (agent, model), values in sorted(grouped.items()):
        eligible = [run for run in values if run.get("eligible_for_official_score")]
        passing = [run for run in eligible if run.get("official_pass")]
        verified = _verified_tasks(eligible)
        task_rates = _task_rates(verified)
        summaries[f"{agent}:{model}"] = {
            "scheduled_runs": len(values),
            "eligible_runs": len(eligible),
            "ineligible_runs": len(values) - len(eligible),
            "submission_valid_runs": sum(
                bool(run.get("submission_valid")) for run in values
            ),
            "budget_compliant_runs": sum(
                bool(run.get("budget_compliant")) for run in values
            ),
            "agent_completed_runs": sum(
                bool(run.get("agent_completed")) for run in values
            ),
            "usage_verified_runs": sum(
                bool(run.get("usage_verified")) for run in values
            ),
            "eligible_passes": len(passing),
            "provisional_pass_rate": (
                len(passing) / len(eligible) if eligible else None
            ),
            **_pass_rates(verified),
            "breakdowns": _breakdowns(verified),
            "task_cluster_95_ci": (
                list(
                    task_cluster_bootstrap_ci(
                        [[rate] for rate in task_rates],
                        replicates=bootstrap_replicates,
                        seed=20260717,
                    )
                )
                if task_rates
                else None
            ),
            "termination_reasons": dict(
                sorted(
                    {
                        reason: sum(
                            run.get("termination_reason") == reason for run in values
                        )
                        for reason in {
                            str(run.get("termination_reason")) for run in values
                        }
                    }.items()
                )
            ),
        }
    return {"root": str(root), "run_count": len(runs), "models": summaries}
