"""Aggregate the `run.json` records under one result root by agent and model.

A task enters the official mean pass@1 only after three distinct eligible run
seeds exist. The bootstrap resamples tasks, then seeds, so the interval
accounts for both levels.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from .runs import load_run_records
from .statistics import Observation, hierarchical_bootstrap_ci, mean_pass_at_1

VERIFIED_SEED_COUNT = 3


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
        observations = [
            Observation(task, int(run["run_seed"]), bool(run.get("official_pass")))
            for task, task_runs in verified.items()
            for run in task_runs
        ]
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
            "verified_three_run_tasks": len(verified),
            "official_mean_pass_at_1": (
                mean_pass_at_1(observations) if observations else None
            ),
            "pass_at_3": (
                sum(
                    any(run.get("official_pass") for run in task_runs)
                    for task_runs in verified.values()
                )
                / len(verified)
                if verified
                else None
            ),
            "hierarchical_bootstrap_95_ci": (
                list(
                    hierarchical_bootstrap_ci(
                        observations,
                        replicates=bootstrap_replicates,
                        seed=20260717,
                    )
                )
                if observations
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
