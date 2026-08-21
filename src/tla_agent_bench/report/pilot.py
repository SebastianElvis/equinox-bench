"""Aggregate one evaluation into the numbers a report or a paper states.

`agents` answers "how did each agent do". This module answers the other
questions that an evaluation must answer. It reports check failures, evaluation
groups, task effects, and intervals. The task is the independent unit.

Two scripts used to do this outside the package, each with its own denominator.
They disagreed, and the published rates followed the wrong one. Every rate here
runs through `runs.load_records`, so one eligibility rule settles every
denominator. A run that reached no score is a failed attempt, not a missing
measurement, and it stays in the denominator.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from math import floor
from pathlib import Path
from typing import Any

from ..evaluator import Check
from .runs import load_records, normalize_check_verdicts
from .statistics import pass_at_k, task_cluster_bootstrap_ci

#: The evaluator applies the checks in this order. A report can stop after a
#: check to describe a less strict evaluation.
CHECK_ORDER: tuple[str, ...] = tuple(check.value for check in Check)

#: The bootstrap seed is fixed, so two runs of this module agree.
BOOTSTRAP_SEED = 20260717

#: The main campaign runs this many attempts of each task. Follow-up campaigns
#: can supply a different value without changing the main campaign result.
REPORTED_K = 3


def _cohort(run: dict[str, Any]) -> str:
    return str(run.get("cohort") or "unrecorded")


def _checks(run: dict[str, Any]) -> dict[str, bool]:
    score = run.get("score")
    if not isinstance(score, dict):
        return {}
    return normalize_check_verdicts(score.get("checks"))


def _passed(run: dict[str, Any]) -> bool:
    return bool(run.get("official_pass"))


def _rate(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Report one rate with the denominator that produced it."""

    passes = sum(_passed(run) for run in runs)
    return {
        "passed": passes,
        "eligible": len(runs),
        "rate": passes / len(runs) if runs else None,
    }


def _percentile(values: list[float], probability: float) -> float | None:
    """Return one deterministic linearly interpolated percentile."""

    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = floor(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def _distribution(values: list[float]) -> dict[str, float | int | None]:
    return {
        "count": len(values),
        "median": _percentile(values, 0.5),
        "q1": _percentile(values, 0.25),
        "q3": _percentile(values, 0.75),
    }


def _numeric(run: dict[str, Any], key: str) -> float | None:
    value = run.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def resource_metrics(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Report token and duration measurements for one eligible run set."""

    token_pairs = [
        (run, value)
        for run in runs
        if (value := _numeric(run, "tokens_used")) is not None
    ]
    duration_values = [
        value
        for run in runs
        if (value := _numeric(run, "duration_seconds")) is not None
    ]
    tokens = [value for _, value in token_pairs]
    successful_tokens = [
        value for run, value in token_pairs if _passed(run)
    ]
    failed_tokens = [
        value for run, value in token_pairs if not _passed(run)
    ]
    total_tokens = sum(tokens)
    passes = sum(_passed(run) for run in runs)
    return {
        "recorded_token_runs": len(tokens),
        "total_tokens": total_tokens,
        "successful_runs_per_million_tokens": (
            1_000_000.0 * passes / total_tokens if total_tokens else None
        ),
        "successful_run_tokens": _distribution(successful_tokens),
        "failed_run_tokens": _distribution(failed_tokens),
        "recorded_duration_runs": len(duration_values),
        "total_duration_seconds": sum(duration_values),
        "duration_seconds": _distribution(duration_values),
        "budget_noncompliant_runs": sum(
            run.get("budget_compliant") is False for run in runs
        ),
    }


def _group(runs: list[dict[str, Any]], key: str) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for run in runs:
        grouped[str(run.get(key))].append(run)
    return dict(sorted(grouped.items()))


def check_progress(runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Report how many runs survive the conjunction through each stage.

    A run that reached no score survives no stage, because the package check is
    the first stage and that run failed it.
    """

    progress: list[dict[str, Any]] = []
    for index, check in enumerate(CHECK_ORDER):
        prefix = CHECK_ORDER[: index + 1]
        survivors = sum(
            1
            for run in runs
            if (checks := _checks(run)) and all(checks.get(name, False) for name in prefix)
        )
        progress.append(
            {
                "check": check,
                "survivors": survivors,
                "eligible": len(runs),
                "rate": survivors / len(runs) if runs else None,
            }
        )
    return progress


def check_rejections(runs: list[dict[str, Any]]) -> dict[str, int]:
    """Count the runs each check rejected, including consequential failures."""

    counts = Counter()
    for run in runs:
        for check, value in _checks(run).items():
            if not value:
                counts[check] += 1
    return {check: counts.get(check, 0) for check in CHECK_ORDER}


def failure_signatures(runs: list[dict[str, Any]]) -> dict[str, int]:
    """Group the runs by the exact set of checks that rejected them.

    A signature is more honest than a first-blocking-check count, because the
    evaluator runs every check on every submission. Two checks that always fail
    together are one finding, not two.
    """

    counts: Counter[str] = Counter()
    for run in runs:
        checks = _checks(run)
        if not checks:
            counts["no check reached"] += 1
            continue
        failed = tuple(check for check in CHECK_ORDER if not checks.get(check, False))
        counts[", ".join(failed) if failed else "passed every check"] += 1
    return dict(counts.most_common())


def _pass_at_k_by_task(
    runs: list[dict[str, Any]], *, k: int = REPORTED_K
) -> dict[str, list[float]]:
    """Give the pass@k values of every task, one for each configuration.

    One configuration and one task make one attempt group. The group enters
    this mapping only when it holds k runs under k distinct seeds, because an
    incomplete group would report a pass@k over fewer attempts than the name
    states. The task keys the result, so a caller that resamples tasks keeps
    every configuration of one task together.
    """

    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for run in runs:
        groups[(str(run.get("task_id")), str(run.get("model")))].append(run)
    rates: dict[str, list[float]] = defaultdict(list)
    for (task, _model), group in sorted(groups.items()):
        seeds = {int(run.get("run_seed") or 0) for run in group}
        if len(group) != k or len(seeds) != k:
            continue
        rates[task].append(
            pass_at_k(sum(_passed(run) for run in group), len(group), k)
        )
    return dict(rates)


def _pass_at_k_record(
    runs: list[dict[str, Any]], replicates: int, *, k: int = REPORTED_K
) -> dict[str, Any]:
    """Report the pass@k of one run set with the groups that produced it.

    The interval resamples tasks and keeps each sampled task's configurations
    together, so the task stays the independent unit.
    """

    by_task = _pass_at_k_by_task(runs, k=k)
    values = [rate for rates in by_task.values() for rate in rates]
    groups = len({(str(run.get("task_id")), str(run.get("model"))) for run in runs})
    return {
        "k": k,
        "complete_groups": len(values),
        "incomplete_groups": groups - len(values),
        "solved_groups": sum(rate > 0 for rate in values),
        "pass_at_k": (sum(values) / len(values) if values else None),
        "task_cluster_95_ci": (
            list(
                task_cluster_bootstrap_ci(
                    list(by_task.values()),
                    replicates=replicates,
                    seed=BOOTSTRAP_SEED,
                )
            )
            if len(by_task) > 1
            else None
        ),
    }


def summarize_pilot(
    source: Path, *, k: int = REPORTED_K, bootstrap_replicates: int = 10_000
) -> dict[str, Any]:
    """Aggregate one evaluation from a result root or a saved record file."""

    if k < 1:
        raise ValueError("k must be positive")

    runs = load_records(source)
    eligible = [run for run in runs if run.get("eligible_for_official_score")]
    scored = [run for run in eligible if _checks(run)]

    task_pass_at_k = _pass_at_k_by_task(eligible, k=k)
    by_task = {
        task: {
            **_rate(task_runs),
            "cohort": _cohort(task_runs[0]),
            "pass_at_k": (
                sum(rates) / len(rates)
                if (rates := task_pass_at_k.get(task))
                else None
            ),
        }
        for task, task_runs in _group(eligible, "task_id").items()
    }

    by_cohort = {}
    for cohort, cohort_runs in _group(eligible, "cohort").items():
        by_cohort[cohort] = {
            **_rate(cohort_runs),
            "pass_at_k": _pass_at_k_record(cohort_runs, bootstrap_replicates, k=k),
            "tasks": sorted({str(run.get("task_id")) for run in cohort_runs}),
            "check_progress": check_progress(cohort_runs),
        }

    by_agent = {}
    for agent, agent_runs in _group(eligible, "model").items():
        by_agent[agent] = {
            **_rate(agent_runs),
            "pass_at_k": _pass_at_k_record(agent_runs, bootstrap_replicates, k=k),
            "resources": resource_metrics(agent_runs),
            "check_rejections": check_rejections(agent_runs),
            "failure_signatures": failure_signatures(agent_runs),
            "by_cohort": {
                cohort: _rate(values)
                for cohort, values in _group(agent_runs, "cohort").items()
            },
            "check_progress": {
                cohort: check_progress(values)
                for cohort, values in _group(agent_runs, "cohort").items()
            },
        }

    return {
        "source": str(source),
        "generated_runs": len(runs),
        "eligible_runs": len(eligible),
        "runs_that_reached_a_score": len(scored),
        "overall": {
            **_rate(eligible),
            "pass_at_k": _pass_at_k_record(eligible, bootstrap_replicates, k=k),
            "resources": resource_metrics(eligible),
        },
        "by_cohort": by_cohort,
        "by_agent": by_agent,
        "by_task": by_task,
        "check_rejections": check_rejections(eligible),
        "failure_signatures": failure_signatures(eligible),
    }


def _format_rate(record: dict[str, Any]) -> str:
    if record["rate"] is None:
        return "n/a"
    return f"{100.0 * record['rate']:5.1f}% ({record['passed']} of {record['eligible']})"


def _format_pass_at_k(record: dict[str, Any]) -> str:
    """Render the reported result of one group: its pass@k and its coverage."""

    measure = record.get("pass_at_k")
    if not isinstance(measure, dict) or measure.get("pass_at_k") is None:
        return "n/a"
    text = (
        f"pass@{measure['k']} {100.0 * measure['pass_at_k']:5.1f}%"
        f" ({measure['solved_groups']} of {measure['complete_groups']} groups)"
    )
    interval = measure.get("task_cluster_95_ci")
    if interval is not None:
        text += (
            f"   task-clustered 95% CI"
            f" [{100 * interval[0]:.1f}, {100 * interval[1]:.1f}]"
        )
    if measure["incomplete_groups"]:
        text += f"   incomplete groups: {measure['incomplete_groups']}"
    return text


def format_pilot_summary(summary: dict[str, Any]) -> str:
    """Render the summary as the text a report or a paper quotes."""

    lines: list[str] = []
    lines.append(
        f"eligible runs: {summary['eligible_runs']}"
        f"   reached a score: {summary['runs_that_reached_a_score']}"
    )
    overall = summary["overall"]
    lines.append(f"overall: {_format_pass_at_k(overall)}")

    lines.append("")
    lines.append("== By evaluation group ==")
    for cohort, record in summary["by_cohort"].items():
        lines.append(f"  {cohort:16s} {_format_pass_at_k(record)}")

    lines.append("")
    lines.append("== By agent ==")
    for agent, record in summary["by_agent"].items():
        efficiency = record["resources"]["successful_runs_per_million_tokens"]
        efficiency_text = "n/a" if efficiency is None else f"{efficiency:.2f}"
        lines.append(
            f"  {agent:16s} {_format_pass_at_k(record)}  "
            f"success/Mtoken={efficiency_text}"
        )

    lines.append("")
    lines.append("== By task ==")
    for task, record in summary["by_task"].items():
        measure = record["pass_at_k"]
        rendered = "n/a" if measure is None else f"{100.0 * measure:5.1f}%"
        lines.append(
            f"  {task:32s} {record['cohort']:15s} pass@k {rendered}"
            f"   ({record['passed']} of {record['eligible']} attempts passed)"
        )

    lines.append("")
    lines.append("== Check rejections, including consequential failures ==")
    for check, count in summary["check_rejections"].items():
        lines.append(f"  {check:22s} {count}")

    lines.append("")
    lines.append("== Failure signatures ==")
    for signature, count in summary["failure_signatures"].items():
        lines.append(f"  {signature:56s} {count}")

    return "\n".join(lines)
