"""Derive descriptive agent-behavior findings from public evidence.

The public run table records official checks and resource use. The process
artifact records count-only generation events. This module joins those two
tables by public identity. It reports descriptive contrasts only. It does not
infer that a process event caused an official outcome.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from statistics import median
from typing import Any, Iterable

from ..evaluator import Check
from .statistics import phi_coefficient


CHECK_ORDER = tuple(check.value for check in Check)

#: The three gates that a candidate must pass before an acceptance verdict
#: reads a behavior comparison. They establish that a module exists, that it
#: runs inside the budget, and that it is not empty.
PREREQUISITE_CHECKS = (
    Check.PACKAGE_BUILD,
    Check.EXECUTION,
    Check.MULTIPLE_STATE,
)

#: The two behavior gates. The evaluator applies both of them to every scored
#: submission, so neither direction result depends on the other one.
DIRECTION_CHECKS = (Check.REQUIRED_BEHAVIOR, Check.EXTRA_BEHAVIOR)
STRATEGY_FEATURES = (
    "shell_commands",
    "sany_calls",
    "tlc_calls",
    "alternate_config_tlc_calls",
    "diagnostic_variant_commands",
    "background_shell_commands",
    "parallel_tool_batches",
    "solution_change_events",
    "tool_timeout_events",
)


def _mapping(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    return value


def _records(value: Any, name: str) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a list")
    return [_mapping(item, name) for item in value]


def _identity(record: dict[str, Any]) -> tuple[str, str, str, int]:
    return (
        str(record.get("agent")),
        str(record.get("model")),
        str(record.get("task")),
        int(record.get("seed") or 0),
    )


def _rate(passed: int, runs: int) -> float | None:
    return passed / runs if runs else None


def _median(rows: Iterable[dict[str, Any]], name: str) -> float | None:
    values = [
        float(row[name])
        for row in rows
        if isinstance(row.get(name), (int, float))
        and not isinstance(row.get(name), bool)
    ]
    return float(median(values)) if values else None


def _semantic_direction(checks: dict[str, Any]) -> str:
    if checks.get(Check.PACKAGE_BUILD.value) != "pass":
        return "no_behavior_result"
    required = checks.get(Check.REQUIRED_BEHAVIOR.value)
    extra = checks.get(Check.EXTRA_BEHAVIOR.value)
    if required not in {"pass", "fail"} or extra not in {"pass", "fail"}:
        return "no_behavior_result"
    if required == "pass" and extra == "pass":
        return "behavior_agreement"
    if required == "fail" and extra == "pass":
        return "omitted_source_behavior"
    if required == "pass" and extra == "fail":
        return "admitted_extra_behavior"
    return "bidirectional_behavior_disagreement"


def _resource_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "runs": len(rows),
        "median_tokens": _median(rows, "tokens_used"),
        "median_tool_calls": _median(rows, "tool_calls"),
        "median_duration_seconds": _median(rows, "duration_seconds"),
    }


def _check_attrition(rows: list[dict[str, Any]]) -> dict[str, Any]:
    survivors = list(rows)
    previous = len(rows)
    stages: list[dict[str, Any]] = []
    for name in CHECK_ORDER:
        survivors = [
            row for row in survivors if row["checks"].get(name) == "pass"
        ]
        stages.append(
            {
                "check": name,
                "surviving_runs": len(survivors),
                "survival_rate": _rate(len(survivors), len(rows)),
                "newly_rejected_runs": previous - len(survivors),
            }
        )
        previous = len(survivors)
    return {
        "eligible_runs": len(rows),
        "stages": stages,
    }


def _passed(row: dict[str, Any], check: Check) -> bool:
    return row["checks"].get(check.value) == "pass"


def _behavior_gates(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Report the two behavior directions as two independent gates.

    `_check_attrition` reads the five checks as one ladder, so it counts a
    direction only over the runs that already passed the direction before it.
    That order understates the second direction. This function applies each
    direction to the same input set: the runs that pass the three prerequisite
    gates. The two counts are therefore comparable, and their conjunction is
    bounded trace equivalence.
    """

    admitted = [
        row
        for row in rows
        if all(_passed(row, check) for check in PREREQUISITE_CHECKS)
    ]
    required = sum(_passed(row, Check.REQUIRED_BEHAVIOR) for row in admitted)
    extra = sum(_passed(row, Check.EXTRA_BEHAVIOR) for row in admitted)
    both = sum(
        all(_passed(row, check) for check in DIRECTION_CHECKS)
        for row in admitted
    )
    # Name each mixed class by the direction that fails, because the failure is
    # what a repair must act on. `admitted_extra_behavior` therefore holds the
    # runs that keep every source behavior and add behavior of their own.
    admitted_extra = required - both
    omitted_source = extra - both
    bidirectional = len(admitted) - both - admitted_extra - omitted_source
    expected_bidirectional = (
        (omitted_source + bidirectional)
        * (admitted_extra + bidirectional)
        / len(admitted)
        if admitted
        else None
    )
    return {
        "eligible_runs": len(rows),
        "admitted_runs": len(admitted),
        "admission_rate": _rate(len(admitted), len(rows)),
        "required_behavior_passes": required,
        "required_behavior_rate": _rate(required, len(admitted)),
        "extra_behavior_passes": extra,
        "extra_behavior_rate": _rate(extra, len(admitted)),
        "trace_equivalence_passes": both,
        "trace_equivalence_rate": _rate(both, len(admitted)),
        "admitted_extra_behavior": admitted_extra,
        "omitted_source_behavior": omitted_source,
        "one_direction_only": admitted_extra + omitted_source,
        "bidirectional_behavior_disagreement": bidirectional,
        "expected_bidirectional_if_independent": expected_bidirectional,
        "direction_association": phi_coefficient(
            both, admitted_extra, omitted_source, bidirectional
        ),
    }


def _outcome_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    passed = [row for row in rows if row["official_pass"]]
    failed = [row for row in rows if not row["official_pass"]]
    directions = Counter(str(row["semantic_direction"]) for row in rows)
    signatures = Counter(str(row["failure_signature"]) for row in rows)
    return {
        "runs": len(rows),
        "official_passes": len(passed),
        "official_failures": len(failed),
        "official_pass_rate": _rate(len(passed), len(rows)),
        "budget_noncompliant_runs": sum(
            row.get("budget_compliant") is False for row in rows
        ),
        "submission_invalid_runs": sum(
            row.get("submission_valid") is False for row in rows
        ),
        "behavior_direction": dict(sorted(directions.items())),
        "failure_signatures": dict(sorted(signatures.items())),
        "check_attrition": _check_attrition(rows),
        "behavior_gates": _behavior_gates(rows),
        "resources": {
            "passed": _resource_summary(passed),
            "failed": _resource_summary(failed),
        },
    }


def _feature_association(
    rows: list[dict[str, Any]], name: str
) -> dict[str, Any]:
    present = [row for row in rows if int(row[name]) > 0]
    absent = [row for row in rows if int(row[name]) == 0]
    passed = [row for row in rows if row["official_pass"]]
    failed = [row for row in rows if not row["official_pass"]]
    present_passes = sum(row["official_pass"] for row in present)
    absent_passes = sum(row["official_pass"] for row in absent)
    present_rate = _rate(present_passes, len(present))
    absent_rate = _rate(absent_passes, len(absent))
    return {
        "present_runs": len(present),
        "present_passes": present_passes,
        "present_pass_rate": present_rate,
        "absent_runs": len(absent),
        "absent_passes": absent_passes,
        "absent_pass_rate": absent_rate,
        "present_minus_absent_pass_rate": (
            present_rate - absent_rate
            if present_rate is not None and absent_rate is not None
            else None
        ),
        "median_count_in_passed_runs": _median(passed, name),
        "median_count_in_failed_runs": _median(failed, name),
    }


def _strategy_associations(
    rows: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    return {
        name: _feature_association(rows, name) for name in STRATEGY_FEATURES
    }


def _trace_coverage(rows: list[dict[str, Any]]) -> dict[str, int]:
    complete = sum(row["trace_complete"] is True for row in rows)
    return {
        "runs": len(rows),
        "complete_traces": complete,
        "excluded_incomplete_traces": len(rows) - complete,
    }


def _attempt_summary(
    rows: list[dict[str, Any]], *, expected_attempts: int
) -> dict[str, Any]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[(str(row["model"]), str(row["task"]))].append(row)
    complete: list[tuple[tuple[str, str], list[dict[str, Any]]]] = []
    incomplete: list[dict[str, Any]] = []
    for identity, values in sorted(groups.items()):
        seeds = sorted(int(row["seed"]) for row in values)
        if (
            len(values) == expected_attempts
            and len(set(seeds)) == expected_attempts
        ):
            complete.append((identity, values))
        else:
            incomplete.append(
                {
                    "model": identity[0],
                    "task": identity[1],
                    "runs": len(values),
                    "seeds": seeds,
                }
            )
    distribution = dict.fromkeys(
        (str(value) for value in range(expected_attempts + 1)), 0
    )
    mixed: list[dict[str, Any]] = []
    for (model, task), values in complete:
        passed_seeds = sorted(
            int(row["seed"]) for row in values if row["official_pass"]
        )
        pass_count = len(passed_seeds)
        distribution[str(pass_count)] += 1
        if 0 < pass_count < expected_attempts:
            mixed.append(
                {
                    "model": model,
                    "task": task,
                    "passes": pass_count,
                    "passed_seeds": passed_seeds,
                }
            )
    return {
        "expected_attempts": expected_attempts,
        "model_task_groups": len(groups),
        "complete_groups": len(complete),
        "incomplete_groups": incomplete,
        "pass_count_distribution": distribution,
        "mixed_groups": mixed,
    }


def analyze_agent_behavior(
    runs_payload: dict[str, Any],
    process_payload: dict[str, Any],
    *,
    expected_attempts: int = 3,
) -> dict[str, Any]:
    """Return recomputable descriptive insights from two public artifacts."""

    if expected_attempts < 1:
        raise ValueError("expected attempts must be at least one")

    runs = _records(runs_payload.get("runs"), "public runs")
    process_records = _records(
        process_payload.get("run_records"), "process records"
    )
    if len(runs) != len(process_records):
        raise ValueError("run and process record counts do not match")
    run_by_identity = {_identity(run): run for run in runs}
    process_by_identity = {
        _identity(record): record for record in process_records
    }
    if len(run_by_identity) != len(runs):
        raise ValueError("public run identities are not unique")
    if len(process_by_identity) != len(process_records):
        raise ValueError("process identities are not unique")
    if set(run_by_identity) != set(process_by_identity):
        raise ValueError("run and process identities do not match")

    rows: list[dict[str, Any]] = []
    for identity in sorted(run_by_identity):
        run = run_by_identity[identity]
        process = process_by_identity[identity]
        if run.get("eligible_for_official_score") is False:
            continue
        trace_complete = process.get("trace_complete")
        if not isinstance(trace_complete, bool):
            raise ValueError("process trace_complete must be Boolean")
        checks = _mapping(run.get("checks"), "public checks")
        row = {
            "agent": identity[0],
            "model": identity[1],
            "task": identity[2],
            "seed": identity[3],
            "official_pass": run.get("official_pass") is True,
            "budget_compliant": run.get("budget_compliant"),
            "submission_valid": run.get("submission_valid"),
            "tokens_used": run.get("tokens_used"),
            "tool_calls": run.get("tool_calls"),
            "duration_seconds": run.get("duration_seconds"),
            "checks": checks,
            "semantic_direction": _semantic_direction(checks),
            "failure_signature": str(process.get("failure_signature")),
            "trace_complete": trace_complete,
        }
        for name in STRATEGY_FEATURES:
            value = process.get(name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"invalid process feature: {name}")
            row[name] = value
        rows.append(row)

    by_model: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_model[str(row["model"])].append(row)
    complete_process_rows = [
        row for row in rows if row["trace_complete"] is True
    ]
    complete_process_by_model = {
        model: [
            row for row in values if row["trace_complete"] is True
        ]
        for model, values in by_model.items()
    }
    return {
        "schema_version": "1.5",
        "kind": "clean_evaluation_agent_behavior_insights",
        "note": (
            "Descriptive findings recomputed from eligible rows in the public "
            "scored run table and the count-only process evidence. Evaluator "
            "infrastructure errors stay in the planned matrix but do not enter "
            "these outcome statistics. A process association does not establish "
            "a cause. Process-feature contrasts exclude a run when its trace "
            "contains a parse error. `check_attrition` reads the five checks "
            "as one ladder. `behavior_gates` instead applies each behavior "
            "direction to the runs that pass the three prerequisite gates, so "
            "its two direction counts share one input set and its rates divide "
            "by `admitted_runs`. `behavior_direction` uses a third input set: "
            "every run that passes the package-build check."
        ),
        "planned_run_count": len(runs),
        "excluded_run_count": len(runs) - len(rows),
        "run_count": len(rows),
        "overall": _outcome_summary(rows),
        "by_model": {
            model: _outcome_summary(values)
            for model, values in sorted(by_model.items())
        },
        "process_trace_coverage": {
            "overall": _trace_coverage(rows),
            "by_model": {
                model: _trace_coverage(values)
                for model, values in sorted(by_model.items())
            },
        },
        "strategy_associations": {
            "overall": _strategy_associations(complete_process_rows),
            "by_model": {
                model: _strategy_associations(values)
                for model, values in sorted(
                    complete_process_by_model.items()
                )
            },
        },
        "attempt_consistency": _attempt_summary(
            rows, expected_attempts=expected_attempts
        ),
    }
