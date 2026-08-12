"""Measure the surface structure of the archived candidate modules.

The record answers one question: does a measurable property of the submitted
text separate a candidate that passes from a candidate that fails? A module
size differs between an easy task and a hard one, so the aggregate also pairs
the two outcomes inside one task. Every field is a count. The record holds no
candidate text.
"""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from statistics import median
from typing import Any

from tla_agent_bench.interface import declared_interface
from tla_agent_bench.tla.modules import strip_comments_and_strings

#: The candidate file that every submission must declare.
CANDIDATE_MODULE = "Solution.tla"

#: A line that opens a new top-level construct also ends the construct above
#: it. TLA+ continues a declaration over as many lines as it needs, so a
#: measure that reads one line only undercounts a wrapped declaration.
_BOUNDARY = (
    r"(?:[A-Za-z_][A-Za-z0-9_]*\s*(?:\([^)]*\))?\s*=="
    r"|-{4,}|={4,}|CONSTANTS?\b|VARIABLES?\b|ASSUME\b|EXTENDS\b|LOCAL\b"
    r"|THEOREM\b)"
)
_BODY = r"([^\n]*(?:\n(?!\s*" + _BOUNDARY + r")[^\n]*)*)"
_VARIABLES = re.compile(r"(?m)^\s*VARIABLES?\b" + _BODY)
_DEFINITION = re.compile(
    r"(?m)^([A-Za-z_][A-Za-z0-9_]*)\s*(?:\([^)]*\))?\s*==" + _BODY
)
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_DISJUNCT = re.compile(r"\\/")

#: The structure measures that the paired comparison reports.
MEASURES = (
    "definitions",
    "action_definitions",
    "next_disjuncts",
    "auxiliary_variables",
)

#: The first gate that rejects a run. A group name is a reader-facing label,
#: so it names the check rather than the record field.
GROUPS = (
    "invalid submission",
    "package build",
    "execution",
    "one behavior direction",
    "both behavior directions",
    "passes every gate",
)


def module_structure(text: str, observable: set[str]) -> dict[str, int]:
    """Return the surface counts of one candidate module."""

    stripped = strip_comments_and_strings(text)
    declared: set[str] = set()
    for match in _VARIABLES.finditer(stripped):
        declared.update(_NAME.findall(match.group(1)))
    bodies: dict[str, str] = {}
    for match in _DEFINITION.finditer(stripped):
        bodies.setdefault(match.group(1), match.group(2))
    return {
        "declared_variables": len(declared),
        "auxiliary_variables": len(declared - observable),
        "missing_observable_variables": len(observable - declared),
        "definitions": len(bodies),
        "action_definitions": sum("'" in body for body in bodies.values()),
        "next_disjuncts": len(_DISJUNCT.findall(bodies.get("Next", ""))),
    }


def _group(run: dict[str, Any]) -> str:
    if run.get("submission_valid") is not True:
        return GROUPS[0]
    checks = run.get("checks") or {}
    if checks.get("package_build") != "pass":
        return GROUPS[1]
    if checks.get("execution") != "pass" or checks.get("multiple_state") != "pass":
        return GROUPS[2]
    required = checks.get("required_behavior") == "pass"
    extra = checks.get("extra_behavior") == "pass"
    if required and extra:
        return GROUPS[5]
    return GROUPS[3] if required or extra else GROUPS[4]


def _summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    summary: dict[str, Any] = {"runs": len(rows)}
    for measure in MEASURES:
        summary[measure] = median(row[measure] for row in rows)
    summary["runs_with_auxiliary_state"] = sum(
        row["auxiliary_variables"] > 0 for row in rows
    )
    summary["runs_missing_an_observable_variable"] = sum(
        row["missing_observable_variables"] > 0 for row in rows
    )
    return summary


def _paired(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare the two outcomes inside each task that records both.

    A task fixes the protocol, so this comparison removes the task difficulty
    that a group median carries.
    """

    outcomes: dict[str, dict[bool, list[dict[str, Any]]]] = defaultdict(
        lambda: {True: [], False: []}
    )
    for row in rows:
        if row["group"] == GROUPS[0]:
            continue
        outcomes[row["task"]][row["official_pass"]].append(row)
    tasks = [
        value
        for value in outcomes.values()
        if value[True] and value[False]
    ]
    measures: dict[str, Any] = {}
    for measure in MEASURES:
        larger = smaller = 0
        for value in tasks:
            passed = median(row[measure] for row in value[True])
            failed = median(row[measure] for row in value[False])
            larger += failed > passed
            smaller += failed < passed
        measures[measure] = {
            "failing_larger": larger,
            "failing_smaller": smaller,
            "tied": len(tasks) - larger - smaller,
            "passing_median": median(
                median(row[measure] for row in value[True]) for value in tasks
            )
            if tasks
            else None,
            "failing_median": median(
                median(row[measure] for row in value[False]) for value in tasks
            )
            if tasks
            else None,
        }
    return {"tasks": len(tasks), "measures": measures}


def analyze_candidate_structure(
    *,
    submissions: list[dict[str, Any]],
    runs: list[dict[str, Any]],
    task_root: Path,
) -> dict[str, Any]:
    """Return one structure record for each archived candidate module."""

    files = {
        (
            str(record.get("model")),
            str(record.get("task")),
            int(record.get("seed") or 0),
        ): record.get("files") or {}
        for record in submissions
    }
    observable: dict[str, set[str]] = {}
    rows: list[dict[str, Any]] = []
    unparsed = 0
    for run in runs:
        task = str(run.get("task"))
        model = str(run.get("model"))
        seed = int(run.get("seed") or 0)
        text = files.get((model, task, seed), {}).get(CANDIDATE_MODULE)
        if text is None:
            unparsed += 1
            continue
        if task not in observable:
            interface = declared_interface(task_root / task)
            if interface is None:
                raise ValueError(f"task declares no observable interface: {task}")
            observable[task] = set(interface.variables)
        row = {
            "model": model,
            "task": task,
            "seed": seed,
            "group": _group(run),
            "official_pass": run.get("official_pass") is True,
        }
        row.update(module_structure(text, observable[task]))
        rows.append(row)
    by_group = {
        group: _summary([row for row in rows if row["group"] == group])
        for group in GROUPS
        if any(row["group"] == group for row in rows)
    }
    return {
        "kind": "privacy_safe_candidate_structure_evidence",
        "note": (
            "Surface counts over the archived candidate modules. Every field "
            "is a count. The record holds no candidate text, no source text, "
            "and no evaluator output."
        ),
        "schema_version": "1.0",
        "run_count": len(runs),
        "measured_runs": len(rows),
        "runs_without_a_candidate_module": unparsed,
        "overall": _summary(rows),
        "by_group": by_group,
        "paired_outcome": _paired(rows),
        "run_records": sorted(
            rows, key=lambda row: (row["task"], row["model"], row["seed"])
        ),
    }
