"""Aggregate one evaluation into the numbers a report or a paper states.

`agents` answers "how did each agent do". This module answers the other
questions an evaluation has to settle before anyone writes a number down: which
gate rejected what, how the two oracle cohorts compare, how much of the result
one task carries, and how wide the interval is once the task, and not the run,
is the independent unit.

Two scripts used to do this outside the package, each with its own denominator.
They disagreed, and the published rates followed the wrong one. Every rate here
runs through `runs.load_records`, so one eligibility rule settles every
denominator. A run that reached no score is a failed attempt, not a missing
measurement, and it stays in the denominator.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from ..evaluator import Gate
from .runs import load_records
from .statistics import (
    Observation,
    clopper_pearson_interval,
    hierarchical_bootstrap_ci,
)

#: The gate order is the strictness ladder. A verdict is the conjunction over
#: it, so a report can stop at any rung and name a different benchmark.
GATE_ORDER: tuple[str, ...] = tuple(gate.value for gate in Gate)

#: The bootstrap seed is fixed, so two runs of this module agree.
BOOTSTRAP_SEED = 20260717


def _cohort(run: dict[str, Any]) -> str:
    return str(run.get("cohort") or "unrecorded")


def _gates(run: dict[str, Any]) -> dict[str, bool]:
    score = run.get("score")
    if not isinstance(score, dict):
        return {}
    gates = score.get("gates")
    return gates if isinstance(gates, dict) else {}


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


def _group(runs: list[dict[str, Any]], key: str) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for run in runs:
        grouped[str(run.get(key))].append(run)
    return dict(sorted(grouped.items()))


def gate_survival(runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Report how many runs survive the conjunction through each rung.

    A run that reached no score survives no rung, because the package gate is
    the first rung and that run failed it.
    """

    ladder: list[dict[str, Any]] = []
    for index, gate in enumerate(GATE_ORDER):
        prefix = GATE_ORDER[: index + 1]
        survivors = sum(
            1
            for run in runs
            if (gates := _gates(run)) and all(gates.get(name, False) for name in prefix)
        )
        ladder.append(
            {
                "gate": gate,
                "survivors": survivors,
                "eligible": len(runs),
                "rate": survivors / len(runs) if runs else None,
            }
        )
    return ladder


def gate_rejections(runs: list[dict[str, Any]]) -> dict[str, int]:
    """Count the runs each gate rejected, including consequential failures."""

    counts = Counter()
    for run in runs:
        for gate, value in _gates(run).items():
            if not value:
                counts[gate] += 1
    return {gate: counts.get(gate, 0) for gate in GATE_ORDER}


def failure_signatures(runs: list[dict[str, Any]]) -> dict[str, int]:
    """Group the runs by the exact set of gates that rejected them.

    A signature is more honest than a first-blocking-gate count, because the
    evaluator runs every gate on every submission. Two gates that always fail
    together are one finding, not two.
    """

    counts: Counter[str] = Counter()
    for run in runs:
        gates = _gates(run)
        if not gates:
            counts["no gate reached"] += 1
            continue
        failed = tuple(gate for gate in GATE_ORDER if not gates.get(gate, False))
        counts[", ".join(failed) if failed else "passed every gate"] += 1
    return dict(counts.most_common())


def _observations(runs: list[dict[str, Any]]) -> list[Observation]:
    return [
        Observation(str(run.get("task_id")), int(run.get("run_seed") or 0), _passed(run))
        for run in runs
    ]


def _interval(runs: list[dict[str, Any]], replicates: int) -> list[float] | None:
    """Report the task-clustered interval, or nothing when one task is left.

    A bootstrap over one task resamples that task only, so the interval it
    reports would understate the uncertainty rather than measure it.
    """

    observations = _observations(runs)
    if len({item.lineage for item in observations}) < 2:
        return None
    return list(
        hierarchical_bootstrap_ci(
            observations, replicates=replicates, seed=BOOTSTRAP_SEED
        )
    )


def summarize_pilot(
    source: Path, *, bootstrap_replicates: int = 10_000
) -> dict[str, Any]:
    """Aggregate one evaluation from a result root or a frozen record file."""

    runs = load_records(source)
    eligible = [run for run in runs if run.get("eligible_for_official_score")]
    scored = [run for run in eligible if _gates(run)]

    by_task = {
        task: {
            **_rate(task_runs),
            "cohort": _cohort(task_runs[0]),
            "exact_95_ci": list(
                clopper_pearson_interval(
                    sum(_passed(run) for run in task_runs), len(task_runs)
                )
            ),
        }
        for task, task_runs in _group(eligible, "task_id").items()
    }

    by_cohort = {}
    for cohort, cohort_runs in _group(eligible, "cohort").items():
        by_cohort[cohort] = {
            **_rate(cohort_runs),
            "tasks": sorted({str(run.get("task_id")) for run in cohort_runs}),
            "task_clustered_95_ci": _interval(cohort_runs, bootstrap_replicates),
            "gate_survival": gate_survival(cohort_runs),
        }

    by_agent = {}
    for agent, agent_runs in _group(eligible, "model").items():
        by_agent[agent] = {
            **_rate(agent_runs),
            "by_cohort": {
                cohort: _rate(values)
                for cohort, values in _group(agent_runs, "cohort").items()
            },
            "gate_survival": {
                cohort: gate_survival(values)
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
            "task_clustered_95_ci": _interval(eligible, bootstrap_replicates),
        },
        "by_cohort": by_cohort,
        "by_agent": by_agent,
        "by_task": by_task,
        "gate_rejections": gate_rejections(eligible),
        "failure_signatures": failure_signatures(eligible),
    }


def _format_rate(record: dict[str, Any]) -> str:
    if record["rate"] is None:
        return "n/a"
    return f"{100.0 * record['rate']:5.1f}% ({record['passed']} of {record['eligible']})"


def format_pilot_summary(summary: dict[str, Any]) -> str:
    """Render the summary as the text a report or a paper quotes."""

    lines: list[str] = []
    lines.append(
        f"eligible runs: {summary['eligible_runs']}"
        f"   reached a score: {summary['runs_that_reached_a_score']}"
    )
    overall = summary["overall"]
    interval = overall["task_clustered_95_ci"]
    suffix = (
        ""
        if interval is None
        else f"   task-clustered 95% CI [{100 * interval[0]:.1f}, {100 * interval[1]:.1f}]"
    )
    lines.append(f"overall solve rate: {_format_rate(overall)}{suffix}")

    lines.append("")
    lines.append("== By oracle cohort ==")
    for cohort, record in summary["by_cohort"].items():
        interval = record["task_clustered_95_ci"]
        suffix = (
            "   (one task; no task-clustered interval)"
            if interval is None
            else f"   95% CI [{100 * interval[0]:.1f}, {100 * interval[1]:.1f}]"
        )
        lines.append(f"  {cohort:16s} {_format_rate(record)}{suffix}")

    lines.append("")
    lines.append("== By agent ==")
    for agent, record in summary["by_agent"].items():
        cohorts = "  ".join(
            f"{name}={_format_rate(value)}" for name, value in record["by_cohort"].items()
        )
        lines.append(f"  {agent:16s} all={_format_rate(record)}  {cohorts}")

    lines.append("")
    lines.append("== By task ==")
    for task, record in summary["by_task"].items():
        low, high = record["exact_95_ci"]
        lines.append(
            f"  {task:32s} {record['cohort']:15s} {_format_rate(record)}"
            f"   exact 95% CI [{100 * low:4.1f}, {100 * high:5.1f}]"
        )

    lines.append("")
    lines.append("== Gate rejections, including consequential failures ==")
    for gate, count in summary["gate_rejections"].items():
        lines.append(f"  {gate:22s} {count}")

    lines.append("")
    lines.append("== Failure signatures ==")
    for signature, count in summary["failure_signatures"].items():
        lines.append(f"  {signature:56s} {count}")

    return "\n".join(lines)
