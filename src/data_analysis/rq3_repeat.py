"""Plan and analyze the focused RQ3 repeated-execution study."""

from __future__ import annotations

from collections import Counter, defaultdict
import json
from random import Random
from typing import Any

CHECK_ORDER = (
    "package_build",
    "execution",
    "multiple_state",
    "required_behavior",
    "extra_behavior",
)

#: The outcomes that stop an attempt before either equivalence direction runs.
_PRE_EQUIVALENCE_OUTCOMES = (
    "invalid submission",
    "evaluator error",
    "build fails",
    "execution fails",
)

RUN_RECORD_SCHEMA = "1.1"
RUN_RECORD_KIND = "scored_evaluation_run_records"
PLAN_SCHEMA = "1.0"
PLAN_KIND = "rq3_repeat_experiment_plan"


def _mapping(value: object, location: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise TypeError(f"expected an object at {location}")
    return value


def _rows(payload: object, location: str) -> list[dict[str, Any]]:
    root = _mapping(payload, location)
    raw_rows = root.get("runs")
    if not isinstance(raw_rows, list) or not raw_rows:
        raise ValueError(f"expected a nonempty runs list at {location}")
    return [_mapping(row, f"{location}.runs item") for row in raw_rows]


def _scored_rows(payload: object, location: str) -> list[dict[str, Any]]:
    """Return rows from one supported scored evaluation record."""

    root = _mapping(payload, location)
    if root.get("schema_version") != RUN_RECORD_SCHEMA:
        raise ValueError(f"{location} schema version is not {RUN_RECORD_SCHEMA}")
    if root.get("kind") != RUN_RECORD_KIND:
        raise ValueError(f"{location} has an incorrect kind")
    rows = _rows(root, location)
    if _integer(root.get("run_count"), f"{location}.run_count") != len(rows):
        raise ValueError(f"{location} run count is incorrect")
    return rows


def _integer(value: object, location: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"expected an integer at {location}")
    return value


def first_rejection(row: dict[str, Any]) -> str:
    """Return the first public outcome that rejects one attempt."""

    if row.get("submission_valid") is not True:
        return "invalid submission"
    if row.get("evaluator_error") is not None:
        return "evaluator error"
    checks = _mapping(row.get("checks"), "run.checks")
    for check in CHECK_ORDER:
        if checks.get(check) != "pass":
            return check
    if row.get("budget_compliant") is not True:
        return "accounting limit"
    if row.get("official_pass") is True:
        return "pass"
    if row.get("termination") != "completed":
        return "generation termination"
    raise ValueError("a failed run has no rejecting outcome")


def outcome_class(row: dict[str, Any]) -> str:
    """Return the gate outcome of one attempt.

    The two equivalence directions are independent. A cumulative gate order
    hides an extra-behavior check failure behind a required-behavior check
    failure. This classifier reads both checks together. The public record
    does not distinguish a behavior mismatch from a resource limit, so each
    label names the failed check.
    """

    if row.get("submission_valid") is not True:
        return "invalid submission"
    if row.get("evaluator_error") is not None:
        return "evaluator error"
    checks = _mapping(row.get("checks"), "run.checks")
    if checks.get("package_build") != "pass":
        return "build fails"
    if checks.get("execution") != "pass" or checks.get("multiple_state") != "pass":
        return "execution fails"
    required = checks.get("required_behavior") == "pass"
    extra = checks.get("extra_behavior") == "pass"
    if required and extra:
        return first_rejection(row)
    if required:
        return "extra-behavior check fails"
    if extra:
        return "required-behavior check fails"
    return "both behavior checks fail"


def _baseline_zero_pass_tasks(
    payload: object,
    *,
    model: str,
    expected_attempts: int,
) -> tuple[list[dict[str, Any]], str, str]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in _scored_rows(payload, "baseline"):
        if row.get("model") == model:
            grouped[str(row.get("task"))].append(row)
    if not grouped:
        raise ValueError(f"the baseline has no runs for {model}")

    tasks: list[dict[str, Any]] = []
    configurations: set[tuple[str, str]] = set()
    for task, values in sorted(grouped.items()):
        eligible = [
            row for row in values if row.get("eligible_for_official_score") is True
        ]
        seeds = {int(row.get("seed") or 0) for row in eligible}
        if len(eligible) != expected_attempts or len(seeds) != expected_attempts:
            raise ValueError(
                f"{model} needs {expected_attempts} eligible attempts for {task}"
            )
        if any(not isinstance(row.get("official_pass"), bool) for row in eligible):
            raise TypeError(f"baseline attempt has no verdict for {task}")
        configurations.update(
            (str(row.get("agent")), str(row.get("reasoning_effort")))
            for row in eligible
        )
        if any(row.get("official_pass") is True for row in eligible):
            continue
        categories = {str(row.get("category")) for row in eligible}
        digests = {
            str(row["task_digest"])
            for row in eligible
            if row.get("task_digest") is not None
        }
        if len(categories) != 1 or len(digests) > 1:
            raise ValueError(f"baseline task fields disagree for {task}")
        ordered = sorted(eligible, key=lambda row: int(row["seed"]))
        rejections = [first_rejection(row) for row in ordered]
        tasks.append(
            {
                "task": task,
                "category": categories.pop(),
                "task_digest": digests.pop() if digests else None,
                "baseline_rejections": rejections,
                "baseline_seeds": [int(row["seed"]) for row in ordered],
                "stable_gate": len(set(rejections)) == 1,
            }
        )
    if len(configurations) != 1:
        raise ValueError(f"the baseline has multiple configurations for {model}")
    agent, effort = configurations.pop()
    return tasks, agent, effort


def _pattern(task: dict[str, Any]) -> str:
    return "|".join(sorted(set(task["baseline_rejections"])))


def _generation_contract(payload: object, model: str) -> dict[str, Any]:
    """Return the constant generation fields for one baseline model."""

    contract: dict[str, Any] = {}
    rows = [
        row
        for row in _scored_rows(payload, "baseline")
        if row.get("model") == model
    ]
    for field in ("cli_version", "limits", "token_enforcement"):
        values = {json.dumps(row.get(field), sort_keys=True) for row in rows}
        if len(values) != 1:
            raise ValueError(f"the baseline has multiple {field} values for {model}")
        value = rows[0].get(field)
        if value is not None:
            contract[field] = value
    return contract


def _balanced_sample(
    tasks: list[dict[str, Any]], count: int, *, seed: int
) -> list[dict[str, Any]]:
    if count < 1:
        raise ValueError("a task sample must be positive")
    if len(tasks) < count:
        raise ValueError(f"the cohort has {len(tasks)} tasks, but {count} are required")

    random = Random(seed)
    rank = {task["task"]: random.random() for task in tasks}
    remaining = list(tasks)
    selected: list[dict[str, Any]] = []
    pattern_counts: Counter[str] = Counter()
    category_counts: Counter[str] = Counter()
    while len(selected) < count:
        task = min(
            remaining,
            key=lambda item: (
                pattern_counts[_pattern(item)],
                category_counts[item["category"]],
                rank[item["task"]],
                item["task"],
            ),
        )
        remaining.remove(task)
        selected.append(task)
        pattern_counts[_pattern(task)] += 1
        category_counts[task["category"]] += 1
    return sorted(selected, key=lambda item: item["task"])


def plan_rq3_repeat(
    baseline: object,
    *,
    baseline_sha256: str,
    model: str = "gpt-5.6-sol",
    baseline_attempts: int = 3,
    stable_tasks: int = 20,
    mixed_tasks: int = 10,
    confirmation_attempts: int = 10,
    selection_seed: int = 20260821,
    eligible_task_ids: set[str] | None = None,
    dataset_metadata_sha256: str | None = None,
    confirmation_task_digests: dict[str, str] | None = None,
    confirmation_evaluator_image: str | None = None,
    confirmation_evaluator_version: str | None = None,
) -> dict[str, Any]:
    """Select the frozen RQ3 cohort from the frozen baseline record."""

    if baseline_attempts < 1 or confirmation_attempts < 1:
        raise ValueError("attempt counts must be positive")
    tasks, agent, effort = _baseline_zero_pass_tasks(
        baseline,
        model=model,
        expected_attempts=baseline_attempts,
    )
    if eligible_task_ids is not None:
        tasks = [task for task in tasks if task["task"] in eligible_task_ids]
    stable = [task for task in tasks if task["stable_gate"]]
    mixed = [task for task in tasks if not task["stable_gate"]]
    selected_stable = _balanced_sample(stable, stable_tasks, seed=selection_seed)
    selected_mixed = _balanced_sample(mixed, mixed_tasks, seed=selection_seed + 1)
    selected = selected_stable + selected_mixed
    last_baseline_seed = max(
        seed for task in selected for seed in task["baseline_seeds"]
    )
    seeds = list(
        range(
            last_baseline_seed + 1,
            last_baseline_seed + confirmation_attempts + 1,
        )
    )
    plan = {
        "schema_version": PLAN_SCHEMA,
        "kind": PLAN_KIND,
        "status": "frozen",
        "question": (
            "Do failures repeat across attempts, and do repeated failures "
            "occur at the same evaluation gate?"
        ),
        "baseline_runs_sha256": baseline_sha256,
        "configuration": {
            "agent": agent,
            "model": model,
            "reasoning_effort": effort,
            **_generation_contract(baseline, model),
        },
        "baseline_attempts": baseline_attempts,
        "confirmation_attempts": confirmation_attempts,
        "confirmation_seeds": seeds,
        "selection_seed": selection_seed,
        "selection_method": (
            "Balance rejection patterns first and protocol categories second. "
            "Use the selection seed to break ties."
        ),
        "population": {
            "zero_pass_tasks": len(tasks),
            "stable_gate_tasks": len(stable),
            "mixed_gate_tasks": len(mixed),
        },
        "selected_task_count": len(selected),
        "expected_run_count": len(selected) * confirmation_attempts,
        "task_ids": sorted(task["task"] for task in selected),
        "strata": {
            "stable_gate": {
                "population_tasks": len(stable),
                "selected_tasks": selected_stable,
            },
            "mixed_gate": {
                "population_tasks": len(mixed),
                "selected_tasks": selected_mixed,
            },
        },
    }
    if eligible_task_ids is not None:
        plan["eligibility"] = {
            "bounded_behavior_comparison": "satisfied",
            "dataset_metadata_sha256": dataset_metadata_sha256,
        }
    if confirmation_task_digests is not None:
        plan["confirmation_task_digests"] = {
            task["task"]: confirmation_task_digests[task["task"]]
            for task in sorted(selected, key=lambda item: item["task"])
        }
    if confirmation_evaluator_image is not None:
        plan["confirmation_evaluator_image"] = confirmation_evaluator_image
    if confirmation_evaluator_version is not None:
        plan["confirmation_evaluator_version"] = confirmation_evaluator_version
    return plan


def _selected_tasks(plan: dict[str, Any]) -> dict[str, tuple[str, dict[str, Any]]]:
    strata = _mapping(plan.get("strata"), "plan.strata")
    selected: dict[str, tuple[str, dict[str, Any]]] = {}
    for name in ("stable_gate", "mixed_gate"):
        stratum = _mapping(strata.get(name), f"plan.strata.{name}")
        tasks = stratum.get("selected_tasks")
        if not isinstance(tasks, list):
            raise TypeError(f"expected a task list at plan.strata.{name}")
        for raw_task in tasks:
            task = _mapping(raw_task, f"plan.strata.{name}.selected_tasks item")
            task_id = str(task.get("task"))
            if task_id in selected:
                raise ValueError(f"the plan repeats task {task_id}")
            selected[task_id] = (name, task)
    if sorted(selected) != sorted(str(task) for task in plan.get("task_ids", [])):
        raise ValueError("the plan task list does not match its strata")
    return selected


def _directions(row: dict[str, Any]) -> tuple[bool, bool] | None:
    """Return the two equivalence verdicts, or None when neither one ran."""

    if outcome_class(row) in _PRE_EQUIVALENCE_OUTCOMES:
        return None
    checks = _mapping(row.get("checks"), "run.checks")
    return (
        checks.get("required_behavior") == "pass",
        checks.get("extra_behavior") == "pass",
    )


def _task_result(
    task: dict[str, Any], rows: list[dict[str, Any]], *, stratum: str
) -> dict[str, Any]:
    ordered = sorted(rows, key=lambda row: int(row["seed"]))
    passes = [row.get("official_pass") is True for row in ordered]
    rejections = [
        first_rejection(row) for row, passed in zip(ordered, passes) if not passed
    ]
    outcomes = [outcome_class(row) for row in ordered]
    directions = [
        pair for pair in (_directions(row) for row in ordered) if pair is not None
    ]
    counts = Counter(rejections)
    maximum = max(counts.values(), default=0)
    modal = sorted(gate for gate, count in counts.items() if count == maximum)
    original = task["baseline_rejections"][0] if task["stable_gate"] else None
    repeated_failure = not any(passes)
    return {
        "task": task["task"],
        "stratum": stratum,
        "category": task["category"],
        "baseline_rejections": task["baseline_rejections"],
        "confirmation_seeds": [int(row["seed"]) for row in ordered],
        "passed_seeds": [
            int(row["seed"]) for row, passed in zip(ordered, passes) if passed
        ],
        "confirmation_passes": sum(passes),
        "confirmation_failures": len(rejections),
        "repeated_failure": repeated_failure,
        "confirmation_rejections": rejections,
        "confirmation_outcomes": outcomes,
        "identical_confirmation_outcome": len(set(outcomes)) == 1,
        "equivalence_stage_runs": len(directions),
        "extra_behavior_failures": sum(not extra for _, extra in directions),
        "required_behavior_failures": sum(not required for required, _ in directions),
        "distinct_confirmation_gates": len(counts),
        "modal_confirmation_gates": modal,
        "modal_gate_share": maximum / len(rejections) if rejections else None,
        "repeated_original_gate": bool(
            original and len(rejections) >= 2 and set(rejections) == {original}
        ),
        "converged_gate": bool(len(rejections) >= 2 and len(set(rejections)) == 1),
    }


def _summary(tasks: list[dict[str, Any]], seeds: list[int]) -> dict[str, Any]:
    distribution = dict.fromkeys((str(value) for value in range(len(seeds) + 1)), 0)
    for task in tasks:
        distribution[str(task["confirmation_passes"])] += 1
    recovered: set[str] = set()
    curve = []
    for attempt, seed in enumerate(seeds, start=1):
        recovered.update(task["task"] for task in tasks if seed in task["passed_seeds"])
        curve.append(
            {"attempt": attempt, "seed": seed, "recovered_tasks": len(recovered)}
        )
    outcomes = Counter(
        outcome for task in tasks for outcome in task["confirmation_outcomes"]
    )
    equivalence_runs = sum(task["equivalence_stage_runs"] for task in tasks)
    return {
        "tasks": len(tasks),
        "repeated_failure_tasks": sum(task["repeated_failure"] for task in tasks),
        "identical_outcome_tasks": sum(
            task["identical_confirmation_outcome"] for task in tasks
        ),
        "outcome_class_counts": dict(sorted(outcomes.items())),
        "equivalence_stage": {
            "runs": equivalence_runs,
            "extra_behavior_failures": sum(
                task["extra_behavior_failures"] for task in tasks
            ),
            "required_behavior_failures": sum(
                task["required_behavior_failures"] for task in tasks
            ),
        },
        "recovered_tasks": sum(not task["repeated_failure"] for task in tasks),
        "pass_count_distribution": distribution,
        "gate_evaluable_tasks": sum(
            task["confirmation_failures"] >= 2 for task in tasks
        ),
        "unanimous_confirmation_gate_tasks": sum(
            task["confirmation_failures"] >= 2
            and task["distinct_confirmation_gates"] == 1
            for task in tasks
        ),
        "recovery_curve": curve,
    }


def analyze_rq3_repeat(
    plan_payload: object,
    baseline_payload: object,
    confirmation_payload: object,
    *,
    plan_sha256: str,
    baseline_sha256: str,
    confirmation_sha256: str,
) -> dict[str, Any]:
    """Compare the frozen baseline with the RQ3 confirmation attempts."""

    plan = _mapping(plan_payload, "plan")
    if plan.get("schema_version") != PLAN_SCHEMA:
        raise ValueError(f"the RQ3 plan schema version is not {PLAN_SCHEMA}")
    if plan.get("kind") != PLAN_KIND:
        raise ValueError("expected an RQ3 repeat experiment plan")
    if plan.get("status") != "frozen":
        raise ValueError("the RQ3 repeat experiment plan is not frozen")
    if plan.get("baseline_runs_sha256") != baseline_sha256:
        raise ValueError("the baseline record does not match the plan")
    selected = _selected_tasks(plan)
    configuration = _mapping(plan.get("configuration"), "plan.configuration")
    confirmation_task_digests = plan.get("confirmation_task_digests")
    if confirmation_task_digests is not None:
        confirmation_task_digests = _mapping(
            confirmation_task_digests, "plan.confirmation_task_digests"
        )
    model = str(configuration.get("model"))
    raw_seeds = plan.get("confirmation_seeds")
    if not isinstance(raw_seeds, list):
        raise TypeError("expected a list at plan.confirmation_seeds")
    seeds = [
        _integer(seed, f"plan.confirmation_seeds[{index}]")
        for index, seed in enumerate(raw_seeds)
    ]
    if not seeds or len(seeds) != len(set(seeds)):
        raise ValueError("the plan needs distinct confirmation seeds")
    if _integer(plan.get("selected_task_count"), "plan.selected_task_count") != len(
        selected
    ):
        raise ValueError("the plan selected task count is incorrect")
    if _integer(
        plan.get("confirmation_attempts"), "plan.confirmation_attempts"
    ) != len(seeds):
        raise ValueError("the plan confirmation attempt count is incorrect")
    if _integer(plan.get("expected_run_count"), "plan.expected_run_count") != (
        len(selected) * len(seeds)
    ):
        raise ValueError("the plan expected run count is incorrect")

    baseline_attempts = _integer(plan.get("baseline_attempts"), "plan.baseline_attempts")
    if baseline_attempts < 1:
        raise ValueError("the plan baseline attempt count must be positive")
    baseline_tasks, agent, effort = _baseline_zero_pass_tasks(
        baseline_payload,
        model=model,
        expected_attempts=baseline_attempts,
    )
    if (agent, effort) != (
        str(configuration.get("agent")),
        str(configuration.get("reasoning_effort")),
    ):
        raise ValueError("the baseline configuration does not match the plan")
    current = {task["task"]: task for task in baseline_tasks}
    for task_id, (_, planned) in selected.items():
        if current.get(task_id) != planned:
            raise ValueError(f"the baseline task does not match the plan: {task_id}")

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in _scored_rows(confirmation_payload, "confirmation"):
        task_id = str(row.get("task"))
        if row.get("model") != model or task_id not in selected:
            raise ValueError(f"unexpected confirmation run: {task_id}")
        for field in (
            "agent",
            "model",
            "reasoning_effort",
            "cli_version",
            "limits",
            "token_enforcement",
        ):
            if field in configuration and row.get(field) != configuration[field]:
                raise ValueError(f"confirmation configuration changed for {task_id}")
        if row.get("eligible_for_official_score") is not True:
            raise ValueError(f"confirmation attempt is not eligible for {task_id}")
        if not isinstance(row.get("official_pass"), bool):
            raise TypeError(f"confirmation attempt has no verdict for {task_id}")
        planned = selected[task_id][1]
        if row.get("category") != planned.get("category"):
            raise ValueError(f"confirmation category changed for {task_id}")
        planned_digest = (
            confirmation_task_digests.get(task_id)
            if confirmation_task_digests is not None
            else planned.get("task_digest")
        )
        observed_digest = row.get("task_digest")
        if planned_digest is not None and observed_digest not in (None, planned_digest):
            raise ValueError(f"confirmation task digest changed for {task_id}")
        expected_image = plan.get("confirmation_evaluator_image")
        if expected_image is not None and row.get("evaluator_image") != expected_image:
            raise ValueError(f"confirmation evaluator image changed for {task_id}")
        expected_version = plan.get("confirmation_evaluator_version")
        if expected_version is not None and row.get("evaluator_version") not in (
            None,
            expected_version,
        ):
            raise ValueError(f"confirmation evaluator version changed for {task_id}")
        grouped[task_id].append(row)

    results = []
    for task_id, (stratum, task) in sorted(selected.items()):
        rows = grouped.get(task_id, [])
        observed_seeds = sorted(int(row.get("seed") or 0) for row in rows)
        if observed_seeds != seeds:
            raise ValueError(f"confirmation attempts are incomplete for {task_id}")
        results.append(_task_result(task, rows, stratum=stratum))

    by_stratum = {
        name: _summary([task for task in results if task["stratum"] == name], seeds)
        for name in ("stable_gate", "mixed_gate")
    }
    by_stratum["stable_gate"]["repeated_original_gate_tasks"] = sum(
        task["repeated_original_gate"]
        for task in results
        if task["stratum"] == "stable_gate"
    )
    by_stratum["mixed_gate"]["converged_gate_tasks"] = sum(
        task["converged_gate"] for task in results if task["stratum"] == "mixed_gate"
    )
    return {
        "schema_version": PLAN_SCHEMA,
        "kind": "rq3_repeat_experiment_results",
        "question": plan["question"],
        "inputs": {
            "plan_sha256": plan_sha256,
            "baseline_runs_sha256": baseline_sha256,
            "confirmation_runs_sha256": confirmation_sha256,
        },
        "configuration": configuration,
        "baseline_attempts": baseline_attempts,
        "confirmation_attempts": len(seeds),
        "unverified_task_digest_attempts": sum(
            row.get("task_digest") is None for rows in grouped.values() for row in rows
        ),
        "overall": _summary(results, seeds),
        "by_stratum": by_stratum,
        "tasks": results,
    }
