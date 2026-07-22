from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any


def load_agent_runs(root: Path) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for path in sorted(root.rglob("run.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        reason = payload.get("termination_reason")
        limit_termination = reason in {
            "wall_time",
            "wall_time_limit",
            "token_limit",
            "tool_call_limit",
        }
        if "official_pass" not in payload:
            normal_eligible = (
                payload.get("exit_code") == 0
                and payload.get("agent_completed")
                and payload.get("usage_verified")
                and reason == "completed"
            )
            payload["eligible_for_official_score"] = bool(
                limit_termination or normal_eligible
            )
            payload["official_pass"] = bool(
                normal_eligible
                and payload.get("budget_compliant")
                and payload.get("submission_valid")
                and isinstance(payload.get("score"), dict)
                and payload["score"].get("passed")
            )
        if reason != "completed" and not limit_termination:
            payload["eligible_for_official_score"] = False
            payload["official_pass"] = None
        docker_resources = payload.get("docker_resources")
        if (
            not isinstance(docker_resources, dict)
            or not docker_resources.get("sufficient", False)
        ):
            payload["eligible_for_official_score"] = False
            payload["official_pass"] = None
        payload["_path"] = str(path)
        runs.append(payload)
    return runs


def summarize_agent_runs(root: Path) -> dict[str, Any]:
    runs = load_agent_runs(root)
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for run in runs:
        grouped[(str(run.get("agent")), str(run.get("model")))].append(run)
    summaries: dict[str, Any] = {}
    for (agent, model), values in sorted(grouped.items()):
        eligible = [run for run in values if run.get("eligible_for_official_score")]
        passing = [
            run
            for run in eligible
            if run.get("official_pass")
        ]
        per_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for run in eligible:
            per_task[str(run["task_id"])].append(run)
        verified = {
            task: task_runs
            for task, task_runs in per_task.items()
            if len({int(run["run_seed"]) for run in task_runs}) == 3
        }
        verified_observations = [
            bool(run.get("official_pass"))
            for task_runs in verified.values()
            for run in task_runs
        ]
        summaries[f"{agent}:{model}"] = {
            "scheduled_runs": len(values),
            "eligible_runs": len(eligible),
            "ineligible_runs": len(values) - len(eligible),
            "submission_valid_runs": sum(bool(run.get("submission_valid")) for run in values),
            "budget_compliant_runs": sum(bool(run.get("budget_compliant")) for run in values),
            "agent_completed_runs": sum(bool(run.get("agent_completed")) for run in values),
            "usage_verified_runs": sum(bool(run.get("usage_verified")) for run in values),
            "eligible_passes": len(passing),
            "provisional_pass_rate": len(passing) / len(eligible) if eligible else None,
            "verified_three_run_tasks": len(verified),
            "official_mean_pass_at_1": (
                sum(verified_observations) / len(verified_observations)
                if verified_observations
                else None
            ),
            "termination_reasons": dict(
                sorted(
                    {
                        reason: sum(
                            run.get("termination_reason") == reason for run in values
                        )
                        for reason in {str(run.get("termination_reason")) for run in values}
                    }.items()
                )
            ),
        }
    return {
        "root": str(root),
        "run_count": len(runs),
        "models": summaries,
    }
