"""Build the Codex pass@3 paper record.

This module reads the public Codex run record and the fixed task set. The paper
keeps separate inline placeholders for Claude values.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from typing import Any

from tla_agent_bench.report.statistics import task_cluster_bootstrap_ci

from .families import FAMILY_LABELS


MODELS = ("gpt-5.6-sol", "gpt-5.6-terra")
MODEL_PREFIXES = {
    "gpt-5.6-sol": "Sol",
    "gpt-5.6-terra": "Terra",
}
CHECKS = (
    "package_build",
    "execution",
    "multiple_state",
    "required_behavior",
    "extra_behavior",
)
ATTEMPTS = 3
BOOTSTRAP_REPLICATES = 10_000
BOOTSTRAP_SEED = 20260717


def _mapping(value: object, location: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"expected an object at {location}")
    return value


def _rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    raw = payload.get("runs")
    if not isinstance(raw, list):
        raise ValueError("expected a runs list")
    return [_mapping(row, "runs item") for row in raw]


def _task_ids(payload: object) -> list[str]:
    if not isinstance(payload, list) or not all(
        isinstance(task, str) for task in payload
    ):
        raise ValueError("expected a task identifier list")
    tasks = sorted(payload)
    if len(tasks) != len(set(tasks)):
        raise ValueError("the task set contains a duplicate")
    return tasks


def _passed(row: dict[str, Any]) -> bool:
    return row.get("official_pass") is True


def _check_passed(row: dict[str, Any], check: str) -> bool:
    return _mapping(row.get("checks"), "run checks").get(check) == "pass"


def _first_rejection(row: dict[str, Any]) -> str:
    if row.get("submission_valid") is not True:
        return "invalid_submission"
    if row.get("evaluator_error") is not None:
        return "evaluator_error"
    for check in CHECKS:
        if not _check_passed(row, check):
            return check
    if row.get("budget_compliant") is not True:
        return "accounting_limit"
    return "pass"


def _interval(values_by_task: list[list[float]]) -> list[float]:
    return list(
        task_cluster_bootstrap_ci(
            values_by_task,
            replicates=BOOTSTRAP_REPLICATES,
            seed=BOOTSTRAP_SEED,
        )
    )


def _model_summary(
    model: str,
    groups: dict[tuple[str, str], list[dict[str, Any]]],
    tasks: list[str],
) -> dict[str, Any]:
    model_groups = [groups[(model, task)] for task in tasks]
    solved = [any(_passed(row) for row in group) for group in model_groups]
    rows = [row for group in model_groups for row in group]
    official = sum(_passed(row) for row in rows)
    five_gate = sum(all(_check_passed(row, check) for check in CHECKS) for row in rows)
    tokens = [float(row["tokens_used"]) for row in rows]
    pass_counts = Counter(sum(_passed(row) for row in group) for group in model_groups)
    return {
        "model": model,
        "tasks": len(tasks),
        "runs": len(rows),
        "solved_groups": sum(solved),
        "pass_at_3": sum(solved) / len(solved),
        "task_cluster_95_ci": _interval([[float(value)] for value in solved]),
        "official_passes": official,
        "five_gate_passes": five_gate,
        "invalid_submissions": sum(
            row.get("submission_valid") is not True for row in rows
        ),
        "evaluator_errors": sum(row.get("evaluator_error") is not None for row in rows),
        "budget_noncompliant_runs": sum(
            row.get("budget_compliant") is not True for row in rows
        ),
        "total_tokens": int(sum(tokens)),
        "median_tokens": median(tokens),
        "official_passes_per_million_tokens": 1_000_000 * official / sum(tokens),
        "pass_multiplicity": {
            str(count): pass_counts[count] for count in range(ATTEMPTS + 1)
        },
    }


def summarize(runs: dict[str, Any], task_set: object) -> dict[str, Any]:
    """Return the validated Codex pass@3 summary."""

    rows = _rows(runs)
    tasks = _task_ids(task_set)
    models = {str(row.get("model")) for row in rows}
    if models != set(MODELS):
        raise ValueError(f"expected only the Codex models, got {sorted(models)}")

    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[(str(row.get("model")), str(row.get("task")))].append(row)
    expected_groups = {(model, task) for model in MODELS for task in tasks}
    if set(groups) != expected_groups:
        raise ValueError("the run record does not match the fixed task set")
    for key, group in groups.items():
        seeds = {int(row.get("seed") or 0) for row in group}
        if len(group) != ATTEMPTS or seeds != {1, 2, 3}:
            raise ValueError(f"{key[0]} does not have seeds 1, 2, and 3 on {key[1]}")

    by_model = {
        model: _model_summary(model, groups, tasks) for model in MODELS
    }
    solved_by_task = {
        task: [
            float(any(_passed(row) for row in groups[(model, task)]))
            for model in MODELS
        ]
        for task in tasks
    }
    solved_groups = int(sum(sum(values) for values in solved_by_task.values()))
    all_rows = [row for model in MODELS for task in tasks for row in groups[(model, task)]]
    admitted = [
        row for row in all_rows if all(_check_passed(row, check) for check in CHECKS[:3])
    ]
    behavior = Counter()
    for row in admitted:
        required = _check_passed(row, "required_behavior")
        extra = _check_passed(row, "extra_behavior")
        behavior[
            "equivalent"
            if required and extra
            else "extra_only"
            if required
            else "omitted_only"
            if extra
            else "both_directions"
        ] += 1

    zero_groups = [
        group for group in groups.values() if not any(_passed(row) for row in group)
    ]
    stable_zero = sum(
        len({_first_rejection(row) for row in group}) == 1 for group in zero_groups
    )
    pass_multiplicity = Counter(
        sum(_passed(row) for row in group) for group in groups.values()
    )

    family_groups: dict[str, list[tuple[str, str]]] = defaultdict(list)
    task_categories: dict[str, str] = {}
    for row in all_rows:
        task_categories.setdefault(str(row["task"]), str(row["category"]))
    for model in MODELS:
        for task in tasks:
            family_groups[task_categories[task]].append((model, task))
    family_rows = []
    for family, keys in family_groups.items():
        family_tasks = {task for _, task in keys}
        family_solved = sum(
            any(_passed(row) for row in groups[key]) for key in keys
        )
        family_rows.append(
            {
                "category": family,
                "label": FAMILY_LABELS[family],
                "tasks": len(family_tasks),
                "groups": len(keys),
                "solved_groups": family_solved,
                "pass_at_3": family_solved / len(keys),
            }
        )
    family_rows.sort(key=lambda row: (row["pass_at_3"], row["label"]))

    official = sum(_passed(row) for row in all_rows)
    tokens = [float(row["tokens_used"]) for row in all_rows]
    return {
        "schema_version": "1.0",
        "kind": "codex_pass_at_3_results",
        "status": "complete",
        "models": list(MODELS),
        "attempts_per_task": ATTEMPTS,
        "task_count": len(tasks),
        "run_count": len(all_rows),
        "group_count": len(groups),
        "solved_groups": solved_groups,
        "pass_at_3": solved_groups / len(groups),
        "task_cluster_95_ci": _interval(list(solved_by_task.values())),
        "official_passes": official,
        "total_tokens": int(sum(tokens)),
        "official_passes_per_million_tokens": 1_000_000 * official / sum(tokens),
        "invalid_submissions": sum(
            row.get("submission_valid") is not True for row in all_rows
        ),
        "evaluator_errors": sum(row.get("evaluator_error") is not None for row in all_rows),
        "five_gate_passes": sum(
            all(_check_passed(row, check) for check in CHECKS) for row in all_rows
        ),
        "check_survival": {
            check: sum(
                all(_check_passed(row, prior) for prior in CHECKS[: index + 1])
                for row in all_rows
            )
            for index, check in enumerate(CHECKS)
        },
        "behavior_outcomes": dict(behavior),
        "pass_multiplicity": {
            str(count): pass_multiplicity[count] for count in range(ATTEMPTS + 1)
        },
        "stable_zero_pass_groups": stable_zero,
        "task_overlap": {
            "both": sum(values == [1.0, 1.0] for values in solved_by_task.values()),
            "sol_only": sum(values == [1.0, 0.0] for values in solved_by_task.values()),
            "terra_only": sum(values == [0.0, 1.0] for values in solved_by_task.values()),
            "neither": sum(values == [0.0, 0.0] for values in solved_by_task.values()),
        },
        "domains": dict(
            Counter(
                str(groups[(MODELS[0], task)][0]["domain"])
                for task in tasks
            )
        ),
        "families": family_rows,
        "by_model": by_model,
    }


def _macro(name: str, value: object) -> str:
    return f"\\newcommand{{\\PassThree{name}}}{{{value}}}"


def _percent(value: object) -> str:
    return f"{100 * float(value):.1f}"


def render_macros(summary: dict[str, Any]) -> str:
    """Render the paper macros for one validated checkpoint summary."""

    sol = _mapping(summary["by_model"]["gpt-5.6-sol"], "Sol summary")
    terra = _mapping(summary["by_model"]["gpt-5.6-terra"], "Terra summary")
    survival = _mapping(summary["check_survival"], "check survival")
    behavior = _mapping(summary["behavior_outcomes"], "behavior outcomes")
    multiplicity = _mapping(summary["pass_multiplicity"], "pass multiplicity")
    overlap = _mapping(summary["task_overlap"], "task overlap")
    families = summary["families"]
    best = max(families, key=lambda row: row["pass_at_3"])
    zero_families = sum(row["solved_groups"] == 0 for row in families)
    lines = [
        "% Generated by `uv run tlaanalysis pass3-checkpoint`. Do not edit this file.",
        "\\newif\\ifResultPreview",
        "\\ResultPreviewfalse",
        _macro("TaskCount", summary["task_count"]),
        _macro("AttemptsPerTask", summary["attempts_per_task"]),
        _macro("CodexRuns", summary["run_count"]),
        _macro("CodexGroups", summary["group_count"]),
        _macro("CodexSolved", summary["solved_groups"]),
        _macro("CodexRate", _percent(summary["pass_at_3"])),
        _macro(
            "CodexRateRange",
            "--".join(_percent(value) for value in summary["task_cluster_95_ci"]),
        ),
        _macro("AttemptPasses", summary["official_passes"]),
        _macro("TotalTokens", f"{summary['total_tokens']:,}"),
        _macro("Efficiency", f"{summary['official_passes_per_million_tokens']:.2f}"),
        _macro("Invalid", summary["invalid_submissions"]),
        _macro("EvaluatorErrors", summary["evaluator_errors"]),
        _macro("FiveGatePasses", summary["five_gate_passes"]),
        _macro("BuildSurvivors", survival["package_build"]),
        _macro("ExecutionSurvivors", survival["execution"]),
        _macro("MultipleStateSurvivors", survival["multiple_state"]),
        _macro("EquivalenceSurvivors", survival["extra_behavior"]),
        _macro("MultipleStateRate", _percent(survival["multiple_state"] / summary["run_count"])),
        _macro("EquivalenceRate", _percent(survival["extra_behavior"] / summary["run_count"])),
        _macro("BehaviorEquivalent", behavior.get("equivalent", 0)),
        _macro("BehaviorExtraOnly", behavior.get("extra_only", 0)),
        _macro("BehaviorOmittedOnly", behavior.get("omitted_only", 0)),
        _macro("BehaviorBoth", behavior.get("both_directions", 0)),
        _macro("ZeroPassGroups", multiplicity["0"]),
        _macro("OnePassGroups", multiplicity["1"]),
        _macro("TwoPassGroups", multiplicity["2"]),
        _macro("ThreePassGroups", multiplicity["3"]),
        _macro("StableZeroPassGroups", summary["stable_zero_pass_groups"]),
        _macro("BothSolvedTasks", overlap["both"]),
        _macro("SolOnlyTasks", overlap["sol_only"]),
        _macro("TerraOnlyTasks", overlap["terra_only"]),
        _macro("NeverSolvedTasks", overlap["neither"]),
        _macro("UnionSolvedTasks", summary["task_count"] - overlap["neither"]),
        _macro("ProtocolFamilies", len(families)),
        _macro("BestFamily", best["label"]),
        _macro("BestFamilyRate", _percent(best["pass_at_3"])),
        _macro("ZeroPassFamilies", zero_families),
    ]
    for model, record in (("Sol", sol), ("Terra", terra)):
        lines.extend(
            [
                _macro(f"{model}Runs", record["runs"]),
                _macro(f"{model}Solved", record["solved_groups"]),
                _macro(f"{model}Rate", _percent(record["pass_at_3"])),
                _macro(
                    f"{model}RateRange",
                    "--".join(_percent(value) for value in record["task_cluster_95_ci"]),
                ),
                _macro(f"{model}Passes", record["official_passes"]),
                _macro(f"{model}FiveGatePasses", record["five_gate_passes"]),
                _macro(f"{model}Invalid", record["invalid_submissions"]),
                _macro(f"{model}EvaluatorErrors", record["evaluator_errors"]),
                _macro(f"{model}TotalTokens", f"{record['total_tokens']:,}"),
                _macro(f"{model}Efficiency", f"{record['official_passes_per_million_tokens']:.2f}"),
            ]
        )
    return "\n".join(lines) + "\n"
