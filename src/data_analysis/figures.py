"""Render the paper figures from the audited public records.

One module holds the artwork, because the three figures share a type face, a
palette, and a marker for each agent. A reader carries one key from the
effectiveness figure to the family and overlap figures.

`families` keeps the protocol-family grouping instead of this module, because
the macro generator reads that grouping and must not need matplotlib.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
import subprocess
from typing import Any

import matplotlib

matplotlib.use("pdf")

from matplotlib import font_manager, pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from .families import Family  # noqa: E402
from .outcomes import five_check_pass  # noqa: E402
from .repeat import (  # noqa: E402
    validate_pass3_groups,
)


#: One color and one marker for each agent. Every generated figure reads this
#: map.
#:
#: The hue names the executor: blue for Claude Code, orange for Codex, and
#: green for OpenCode. The marker repeats the agent for a reader without color.
AGENT_STYLES = {
    "claude-opus-5": ("#08519C", "o"),
    "claude-sonnet-5": ("#6BAED6", "s"),
    "gpt-5.6-sol": ("#A63603", "^"),
    "gpt-5.6-terra": ("#FD8D3C", "D"),
    "zai-coding-plan/glm-5.3": ("#238B45", "P"),
}
AGENT_LABELS = {
    "claude-opus-5": "Claude Code + Opus 5",
    "claude-sonnet-5": "Claude Code + Sonnet 5",
    "gpt-5.6-sol": "Codex + GPT-5.6 Sol",
    "gpt-5.6-terra": "Codex + GPT-5.6 Terra",
    "zai-coding-plan/glm-5.3": "OpenCode + GLM-5.3",
}
FULL_AGENT_LABELS = {
    "claude-opus-5": "Claude Code + Opus 5",
    "claude-sonnet-5": "Claude Code + Sonnet 5",
    "gpt-5.6-sol": "Codex + GPT-5.6 Sol",
    "gpt-5.6-terra": "Codex + GPT-5.6 Terra",
    "zai-coding-plan/glm-5.3": "OpenCode + GLM-5.3",
}

#: A vertical offset separates the agent marks of one family. The family axis is
#: categorical, so the offset displaces no value.
ROW_DODGE = 0.17

#: The blue figure theme of Figure 1: a navy ink, a pale rule, and a neutral
#: range fill. `docs/assets/figure-style.tex` defines the same ink.
INK = "#1B2A41"
RULE_COLOR = "#D9D9D6"
RANGE_COLOR = "#C4C4C0"

#: The two agents that the paper groups as stronger. Figures list them first.
STRONG_AGENTS = ("claude-opus-5", "gpt-5.6-sol")
FIRA_FACES = ("FiraSans-Regular.otf", "FiraSans-Bold.otf", "FiraMono-Regular.otf")

#: Every panel is saved at the width that the paper includes it at, so LaTeX
#: scales no figure and one type size means the same thing in all of them.
#: `\\textwidth` is 455.24pt and `\\columnwidth` is 219.12pt, and a paper panel
#: holds 0.48 of the text width. Both targets round to this value in inches.
PANEL_WIDTH = 3.04

#: Every figure uses one type face, one ink, one rule weight, and one size for
#: each role: an axis label, a tick label, and an in-figure note. Fira Sans is
#: the face of Figure 1, so a chart and a diagram share one type face.
FIGURE_STYLE = {
    "font.family": "Fira Sans",
    "font.monospace": ["Fira Mono"],
    "mathtext.fontset": "custom",
    "mathtext.rm": "Fira Sans",
    "mathtext.default": "regular",
    "font.size": 7,
    "axes.labelsize": 8,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "text.color": INK,
    "axes.labelcolor": INK,
    "axes.edgecolor": "#A0A09B",
    "axes.linewidth": 0.5,
    "xtick.color": INK,
    "ytick.color": INK,
    "pdf.fonttype": 42,
}


def _use_style() -> None:
    """Load the Fira faces that TeX Live ships, then apply the figure style."""

    for name in FIRA_FACES:
        path = subprocess.run(
            ["kpsewhich", name], capture_output=True, text=True, check=False
        ).stdout.strip()
        if not path:
            raise RuntimeError(f"kpsewhich cannot find {name}; install TeX Live fira")
        font_manager.fontManager.addfont(path)
    plt.rcParams.update(FIGURE_STYLE)


def _apply_style(axis: Any) -> None:
    axis.grid(color=RULE_COLOR, linewidth=0.5)
    axis.set_axisbelow(True)
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)
    axis.tick_params(width=0.5)


def _save(figure: Any, output: Path, title: str) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(
        output,
        format="pdf",
        facecolor="white",
        # Keep the Author and Creator fields empty. The submission is
        # double-blind, and a project name in the PDF metadata would leak.
        metadata={
            "Title": title,
            "Author": "",
            "Creator": "",
            "CreationDate": None,
            "ModDate": None,
        },
    )
    plt.close(figure)


@dataclass(frozen=True)
class PlotPoint:
    """The pass@1 and pass@k of one agent."""

    name: str
    solve_rate_percent: float
    #: The attempt count of one group, and the number of groups the rate
    #: covers. The axis label states both, so a reader knows the unit.
    reported_k: int = 1
    task_count: int = 0
    #: The pass share of all planned attempts.
    pass_at_one_percent: float = 0.0


def _mapping(value: object, location: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"expected an object at {location}")
    return value


def _count(value: object, location: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"expected a nonnegative integer at {location}")
    return value


def parse_effectiveness_runs(payload: object) -> list[PlotPoint]:
    """Calculate pass@1 from all planned attempts and pass@k from planned groups."""

    root = _mapping(payload, "runs")
    raw_rows = root.get("runs")
    if not isinstance(raw_rows, list):
        raise ValueError("expected a list at runs.runs")

    grouped: dict[str, list[dict[str, Any]]] = {}
    for raw_row in raw_rows:
        row = _mapping(raw_row, "runs.runs item")
        model = str(row.get("model"))
        if model not in AGENT_STYLES:
            raise ValueError(f"unexpected model in run record: {model}")
        grouped.setdefault(model, []).append(row)

    counts = {len(rows) for rows in grouped.values()}
    if len(counts) != 1 or not counts or next(iter(counts)) == 0:
        raise ValueError("each model must have the same positive run count")

    points: list[PlotPoint] = []
    expected_tasks: set[str] | None = None
    expected_attempts: int | None = None
    for model in AGENT_STYLES:
        if model not in grouped:
            continue
        rows = grouped[model]
        # One model and one task make one attempt group, and the group counts
        # as solved when any attempt passes. That is the reported result.
        groups: dict[str, list[dict[str, Any]]] = {}
        for row in rows:
            groups.setdefault(str(row.get("task")), []).append(row)
        tasks = set(groups)
        if expected_tasks is None:
            expected_tasks = tasks
        elif tasks != expected_tasks:
            raise ValueError("each model must use the same task set")
        attempts = {len(group) for group in groups.values()}
        if len(attempts) != 1:
            raise ValueError(
                f"{model} does not run the same attempt count on every task"
            )
        attempt_count = attempts.pop()
        if expected_attempts is None:
            expected_attempts = attempt_count
        elif attempt_count != expected_attempts:
            raise ValueError("each model must use the same attempt count")
        complete = groups
        solved = sum(
            any(five_check_pass(row) for row in group)
            for group in complete.values()
        )
        points.append(
            PlotPoint(
                name=model,
                solve_rate_percent=100 * solved / len(complete),
                reported_k=attempt_count,
                task_count=len(complete),
                pass_at_one_percent=100
                * sum(five_check_pass(row) for row in rows)
                / len(rows),
            )
        )
    return points


def read_json(path: Path, label: str) -> object:
    """Read one JSON record with a stable error message."""

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read {label} {path}: {error}") from error


def render_effectiveness(
    points: list[PlotPoint], output: Path,
) -> None:
    """Write pass@1 and pass@k for each agent, strong agents first."""

    _use_style()
    figure, axis = plt.subplots(figsize=(PANEL_WIDTH, 2.10))
    figure.subplots_adjust(left=0.17, right=0.98, bottom=0.30, top=0.88)
    ordered = sorted(
        points,
        key=lambda point: (point.name not in STRONG_AGENTS, list(AGENT_STYLES).index(point.name)),
    )
    width = 0.38
    for index, point in enumerate(ordered):
        color, _ = AGENT_STYLES[point.name]
        axis.bar(index - width / 2, point.pass_at_one_percent, width, color=color)
        axis.bar(
            index + width / 2,
            point.solve_rate_percent,
            width,
            color=color,
            alpha=0.4,
        )
    strong = sum(point.name in STRONG_AGENTS for point in ordered)
    if 0 < strong < len(ordered):
        axis.axvline(strong - 0.5, color=INK, linewidth=0.6, linestyle="--")
        for x, text in ((strong / 2 - 0.5, "Stronger"), ((strong + len(ordered)) / 2 - 0.5, "Other")):
            axis.text(x, 96, text, ha="center", va="top", fontsize=6, color=INK)
    axis.set_xticks(
        range(len(ordered)),
        [AGENT_LABELS[point.name].replace(" + ", "\n") for point in ordered],
        fontsize=6.2,
    )
    axis.set_ylim(0, 100)
    axis.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.0f}%"))
    _apply_style(axis)
    axis.grid(axis="x", visible=False)
    axis.set_ylabel("Pass rate")
    axis.legend(
        handles=[
            Patch(color=INK, label="Pass@1"),
            Patch(color=INK, alpha=0.4, label=f"Pass@{ordered[0].reported_k}"),
        ],
        loc="lower left",
        bbox_to_anchor=(0.0, 1.0),
        ncol=2,
        frameon=False,
        fontsize=6,
        borderaxespad=0.0,
    )
    _save(figure, output, "Pass@1 and pass@k by agent")



@dataclass(frozen=True)
class FailureEndings:
    """The failed attempts of one agent, split by where they stop."""

    name: str
    behavior: int
    execution: int
    build: int
    limit: int


#: The parts of a failure bar, from the latest check to a generation limit.
#: Every part except the limit ends when the agent itself submits its output.
FAILURE_PARTS = (
    ("behavior", "#08519C", "G4/G5: wrong behaviour"),
    ("execution", "#6BAED6", "G2/G3: run fails"),
    ("build", "#C6DBEF", "G1: build fails"),
    ("limit", "#BDBDBD", "Generation limit"),
)


def parse_failure_endings(payload: object) -> list[FailureEndings]:
    """Split each agent's failed eligible attempts by the first failed check."""

    rows = [
        _mapping(row, "runs.runs item")
        for row in _mapping(payload, "runs").get("runs", [])
    ]
    output = []
    for model in AGENT_STYLES:
        counts = dict.fromkeys(("behavior", "execution", "build", "limit"), 0)
        for row in rows:
            if (
                row.get("model") != model
                or row.get("eligible_for_official_score") is False
                or five_check_pass(row)
            ):
                continue
            checks = _mapping(row.get("checks"), "run checks")
            if row.get("termination") != "completed":
                counts["limit"] += 1
            elif checks.get("package_build") != "pass":
                counts["build"] += 1
            elif "pass" != checks.get("execution") or "pass" != checks.get(
                "multiple_state"
            ):
                counts["execution"] += 1
            else:
                counts["behavior"] += 1
        if any(counts.values()):
            output.append(FailureEndings(name=model, **counts))
    if not output:
        raise ValueError("the run record holds no failed attempt")
    return output


def render_failure_endings(series: list[FailureEndings], output: Path) -> None:
    """Write one stacked bar of failed attempts for each agent."""

    _use_style()
    figure, axis = plt.subplots(figsize=(PANEL_WIDTH, 1.8))
    figure.subplots_adjust(left=0.40, right=0.98, bottom=0.22, top=0.78)
    ordered = sorted(
        series,
        key=lambda item: (item.name not in STRONG_AGENTS, list(AGENT_STYLES).index(item.name)),
        reverse=True,
    )
    labels = [FULL_AGENT_LABELS[item.name] for item in ordered]
    left = [0] * len(ordered)
    for field, color, label in FAILURE_PARTS:
        values = [getattr(item, field) for item in ordered]
        axis.barh(labels, values, left=left, color=color, height=0.6, label=label)
        left = [base + value for base, value in zip(left, values)]
    _apply_style(axis)
    axis.grid(axis="y", visible=False)
    axis.tick_params(axis="y", labelsize=6.4)
    axis.set_xlabel("Failed attempts")
    axis.legend(
        loc="lower left",
        bbox_to_anchor=(-0.66, 1.0),
        ncol=2,
        frameon=False,
        fontsize=6.2,
        handlelength=1.0,
        columnspacing=0.8,
        borderaxespad=0.0,
    )
    _save(figure, output, "Where failed attempts stop")

@dataclass(frozen=True)
class OverlapColumn:
    """One task, and the agents that pass all five gates on it."""

    task: str
    passers: frozenset[str]
    models: frozenset[str] = frozenset(AGENT_STYLES)

    @property
    def order(self) -> tuple[Any, ...]:
        """Sort passed tasks first, then build a staircase, then by name."""

        members = tuple(name in self.passers for name in AGENT_STYLES)
        return (-len(self.passers), tuple(not member for member in members), self.task)


def parse_overlap_runs(payload: object) -> list[OverlapColumn]:
    """Collect the agents that solve each planned task group."""

    root = _mapping(payload, "runs")
    raw_rows = root.get("runs")
    if not isinstance(raw_rows, list):
        raise ValueError("expected a list at runs.runs")

    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    models: set[str] = set()
    for raw_row in raw_rows:
        row = _mapping(raw_row, "runs.runs item")
        model = str(row.get("model"))
        if model not in AGENT_STYLES:
            raise ValueError(f"unexpected model in run record: {model}")
        task = str(row.get("task"))
        groups.setdefault((model, task), []).append(row)
        models.add(model)

    attempts = {len(group) for group in groups.values()}
    if len(attempts) != 1:
        raise ValueError("each model-task group must use one attempt count")
    attempt_count = attempts.pop()
    passers: dict[str, set[str]] = {}
    for (model, task), group in groups.items():
        seeds = {int(row.get("seed") or 0) for row in group}
        if (
            len(group) == attempt_count
            and len(seeds) == attempt_count
            and any(five_check_pass(row) for row in group)
        ):
            passers.setdefault(task, set()).add(model)

    model_set = frozenset(models)
    columns = [
        OverlapColumn(task=task, passers=frozenset(group), models=model_set)
        for task, group in passers.items()
    ]
    columns.sort(key=lambda column: column.order)
    return columns


def render_overlap(
    columns: list[OverlapColumn], output: Path,
) -> None:
    """Write the one-column figure of which tasks each agent passes."""

    if not columns:
        raise ValueError("expected at least one passed task")

    _use_style()
    figure, axis = plt.subplots(figsize=(PANEL_WIDTH, 2.45))
    figure.subplots_adjust(left=0.45, right=0.985, bottom=0.185, top=0.95)

    model_sets = {column.models for column in columns}
    if len(model_sets) != 1:
        raise ValueError("overlap columns do not use one model set")
    models = model_sets.pop()
    rows = [name for name in AGENT_STYLES if name in models]
    if not rows:
        raise ValueError("expected at least one supported model")

    for index, name in enumerate(rows):
        color, marker = AGENT_STYLES[name]
        position = len(rows) - 1 - index
        held = [
            column_index
            for column_index, column in enumerate(columns)
            if name in column.passers
        ]
        missed = [
            column_index
            for column_index in range(len(columns))
            if column_index not in set(held)
        ]
        axis.scatter(
            missed,
            [position] * len(missed),
            s=3,
            marker=".",
            color=RULE_COLOR,
            zorder=2,
        )
        axis.scatter(
            held,
            [position] * len(held),
            s=13,
            marker=marker,
            color=color,
            edgecolor="white",
            linewidth=0.4,
            zorder=3,
        )

    ticks: list[float] = []
    labels: list[str] = []
    start = 0
    for index in range(1, len(columns) + 1):
        if index == len(columns) or len(columns[index].passers) != len(
            columns[start].passers
        ):
            if start:
                axis.axvline(start - 0.5, color=RULE_COLOR, linewidth=0.5, zorder=1)
            ticks.append((start + index - 1) / 2)
            labels.append(str(len(columns[start].passers)))
            start = index

    axis.set_xticks(ticks)
    axis.set_xticklabels(labels)
    axis.set_yticks(range(len(rows)))
    axis.set_yticklabels(
        [
            f"{AGENT_LABELS[name]} "
            f"({sum(name in column.passers for column in columns)})"
            for name in reversed(rows)
        ],
    )
    axis.set_xlim(-0.8, len(columns) + 1.5)
    axis.set_ylim(-0.6, len(rows) - 0.4)
    _apply_style(axis)
    axis.grid(visible=False)
    axis.set_xlabel("Agents that solve this task")
    _save(figure, output, "Which tasks each agent passes")


def render_families(
    rows: list[Family], output: Path,
) -> None:
    """Write the one-column protocol-family figure."""

    _use_style()
    figure, axis = plt.subplots(figsize=(PANEL_WIDTH, 2.45))
    figure.subplots_adjust(left=0.475, right=0.97, bottom=0.185, top=0.97)

    positions = list(range(len(rows)))
    models = [name for name in AGENT_STYLES if name in rows[0].groups_by_model]
    offsets = {
        name: (index - (len(models) - 1) / 2) * ROW_DODGE
        for index, name in enumerate(models)
    }
    for position, row in zip(positions, rows):
        rates = [row.model_rate_percent(name) for name in models]
        axis.plot(
            [min(rates), max(rates)],
            [position, position],
            color=RANGE_COLOR,
            linewidth=0.8,
            solid_capstyle="round",
            zorder=1,
        )
    for name in models:
        color, marker = AGENT_STYLES[name]
        axis.scatter(
            [row.model_rate_percent(name) for row in rows],
            [position + offsets[name] for position in positions],
            s=15,
            marker=marker,
            color=color,
            edgecolor="white",
            linewidth=0.5,
            zorder=3,
        )

    # The tick label carries the task count, so every row states the number of
    # tasks that its rates average.
    axis.set_yticks(positions)
    axis.set_yticklabels(
        [f"{row.label} ({row.tasks})" for row in rows]
    )
    axis.set_ylim(-0.7, len(rows) - 0.3)
    axis.set_xlim(
        -1.5,
        1.06
        * max(
            row.model_rate_percent(name)
            for row in rows
            for name in models
        ),
    )
    axis.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.0f}%"))
    _apply_style(axis)
    axis.grid(axis="y", visible=False)
    attempts = {row.attempts_per_group for row in rows}
    if len(attempts) != 1:
        raise ValueError("protocol families do not use one attempt count")
    axis.set_xlabel(f"Pass@{attempts.pop()} inside the family")
    _save(figure, output, "Pass@k by protocol family")


@dataclass(frozen=True)
class CheckSurvivalSeries:
    """Hold one agent's cumulative check-survival rates."""

    name: str
    rates: tuple[float, ...]


CHECK_SURVIVAL_LABELS = (
    "Build",
    "Execute",
    "Nontrivial",
    "Required",
    "No extra",
    "Both",
)


def parse_check_survival(payload: object) -> list[CheckSurvivalSeries]:
    """Calculate cumulative check survival for each agent."""

    root = _mapping(payload, "runs")
    raw_rows = root.get("runs")
    if not isinstance(raw_rows, list) or not raw_rows:
        raise ValueError("expected a nonempty list at runs.runs")
    grouped: dict[str, list[dict[str, Any]]] = {}
    for raw_row in raw_rows:
        row = _mapping(raw_row, "runs.runs item")
        model = str(row.get("model"))
        if model not in AGENT_STYLES:
            raise ValueError(f"unexpected model in run record: {model}")
        grouped.setdefault(model, []).append(row)
    validate_pass3_groups(grouped, tuple(AGENT_STYLES))

    series = []
    for model in AGENT_STYLES:
        planned_rows = grouped.get(model)
        rows = (
            [
                row
                for row in planned_rows
                if row.get("eligible_for_official_score") is not False
            ]
            if planned_rows
            else None
        )
        if not rows:
            continue

        def passed(row: dict[str, Any], *checks: str) -> bool:
            verdicts = _mapping(row.get("checks"), "run.checks")
            return all(verdicts.get(check) == "pass" for check in checks)

        prerequisites = ("package_build", "execution", "multiple_state")
        counts = (
            sum(passed(row, "package_build") for row in rows),
            sum(passed(row, "package_build", "execution") for row in rows),
            sum(passed(row, *prerequisites) for row in rows),
            sum(passed(row, *prerequisites, "required_behavior") for row in rows),
            sum(passed(row, *prerequisites, "extra_behavior") for row in rows),
            sum(five_check_pass(row) for row in rows),
        )
        series.append(
            CheckSurvivalSeries(
                name=model,
                rates=tuple(100 * count / len(rows) for count in counts),
            )
        )
    return series


def render_check_survival(
    series: list[CheckSurvivalSeries],
    output: Path,
) -> None:
    """Write the per-agent check-survival figure."""

    if not series:
        raise ValueError("expected at least one check-survival series")
    _use_style()
    figure, axis = plt.subplots(figsize=(PANEL_WIDTH, 2.10))
    figure.subplots_adjust(left=0.17, right=0.98, bottom=0.25, top=0.78)
    positions = list(range(len(CHECK_SURVIVAL_LABELS)))
    series = sorted(series, key=lambda record: record.name not in STRONG_AGENTS)
    for record in series:
        color, marker = AGENT_STYLES[record.name]
        axis.plot(
            positions,
            record.rates,
            color=color,
            marker=marker,
            markersize=4,
            linewidth=1.2 if record.name in STRONG_AGENTS else 1.0,
            linestyle="-" if record.name in STRONG_AGENTS else "--",
            label=FULL_AGENT_LABELS[record.name],
        )

    # The axis starts near the lowest rate, so the five lines separate. The
    # tick labels state the range, so the zoom hides no value.
    low = 10 * math.floor(min(min(record.rates) for record in series) / 10 - 0.5)
    axis.set_ylim(low, 100)
    axis.set_yticks(range(low, 101, 10))
    axis.set_xticks(
        positions, CHECK_SURVIVAL_LABELS, rotation=25, ha="right"
    )
    axis.yaxis.set_major_formatter(
        FuncFormatter(lambda value, _: f"{value:.0f}%")
    )
    _apply_style(axis)
    axis.grid(axis="x", visible=False)
    figure.supylabel(
        "Eligible attempts that pass",
        x=0.015,
        color=FIGURE_STYLE["axes.labelcolor"],
        fontsize=FIGURE_STYLE["axes.labelsize"],
    )

    axis.legend(
        loc="lower left",
        bbox_to_anchor=(0.0, 1.0),
        ncol=2,
        frameon=False,
        fontsize=6,
        handlelength=1.0,
        handletextpad=0.3,
        columnspacing=0.5,
        borderaxespad=0.0,
    )
    _save(figure, output, "Check survival by agent")


@dataclass(frozen=True)
class ConfirmationFigureData:
    """Hold the outcome of every confirmation confirmation execution."""

    tasks: tuple[str, ...]
    outcomes: tuple[tuple[str, ...], ...]


#: The outcome classes, from the least progress to a pass, with the color and
#: the reader-facing label of each one. The darkest color marks a pass, so a
#: reader finds each pass at once.
CONFIRMATION_OUTCOME_STYLES = (
    ("invalid submission", "#BDBDBD", "Invalid package"),
    ("evaluator error", "#969696", "Evaluator error"),
    ("build fails", "#DEEBF7", "Build fails"),
    ("execution fails", "#C6DBEF", "Execution fails"),
    ("both behavior checks fail", "#9ECAE1", "Both checks fail"),
    ("required-behavior check fails", "#6BAED6", "G4 fails"),
    ("extra-behavior check fails", "#4292C6", "G5 fails"),
    ("pass", "#08306B", "Pass"),
)


def parse_confirmation(payload: object) -> ConfirmationFigureData:
    """Read the focused repeated-execution result record."""

    root = _mapping(payload, "results")
    if root.get("schema_version") != "1.0":
        raise ValueError("the confirmation schema version is not 1.0")
    if root.get("kind") != "rq3_repeat_experiment_results":
        raise ValueError("expected a confirmation experiment result record")
    attempts = _count(
        root.get("confirmation_attempts"), "results.confirmation_attempts"
    )
    raw_tasks = root.get("tasks")
    if not isinstance(raw_tasks, list) or not raw_tasks:
        raise ValueError("expected a nonempty results.tasks list")

    known = {name for name, _, _ in CONFIRMATION_OUTCOME_STYLES}
    names, outcomes = [], []
    for index, raw_task in enumerate(raw_tasks):
        task = _mapping(raw_task, f"results.tasks[{index}]")
        row = task.get("confirmation_outcomes")
        if not isinstance(row, list) or len(row) != attempts:
            raise ValueError(f"results.tasks[{index}] does not cover the attempts")
        unknown = sorted({str(outcome) for outcome in row} - known)
        if unknown:
            raise ValueError(f"unexpected confirmation outcome class: {unknown[0]}")
        names.append(str(task.get("task")))
        outcomes.append(tuple(str(outcome) for outcome in row))
    return ConfirmationFigureData(tasks=tuple(names), outcomes=tuple(outcomes))


def render_confirmation(data: ConfirmationFigureData, output: Path) -> None:
    """Show the outcome of every execution of every confirmation task."""

    _use_style()
    attempts = len(data.outcomes[0])
    figure, axis = plt.subplots(figsize=(5.50, 2.55))
    figure.subplots_adjust(left=0.34, right=0.99, bottom=0.34, top=0.99)
    order = {name: index for index, (name, _, _) in enumerate(CONFIRMATION_OUTCOME_STYLES)}
    colors = [color for _, color, _ in CONFIRMATION_OUTCOME_STYLES]
    grid = [[order[outcome] for outcome in row] for row in data.outcomes]
    axis.imshow(
        grid,
        cmap=ListedColormap(colors),
        vmin=-0.5,
        vmax=len(colors) - 0.5,
        aspect="auto",
        interpolation="none",
    )
    axis.set_xticks(range(attempts), [str(number) for number in range(1, attempts + 1)])
    axis.set_yticks(range(len(data.tasks)), data.tasks, family="monospace")
    axis.set_xticks([value - 0.5 for value in range(attempts + 1)], minor=True)
    axis.set_yticks(
        [value - 0.5 for value in range(len(data.tasks) + 1)], minor=True
    )
    axis.grid(which="minor", color="white", linewidth=0.8)
    axis.grid(which="major", visible=False)
    axis.tick_params(which="both", length=0)
    axis.tick_params(axis="y", labelsize=5.6)
    axis.set_xlabel("Execution in the frozen seed order")
    for spine in axis.spines.values():
        spine.set_visible(False)

    # A pass stays in the legend even with no cell, because its absence is
    # the result.
    present = [
        (color, label)
        for name, color, label in CONFIRMATION_OUTCOME_STYLES
        if name == "pass" or any(name in row for row in data.outcomes)
    ]
    axis.legend(
        handles=[
            Patch(facecolor=color, label=label, edgecolor="none")
            for color, label in present
        ],
        loc="upper left",
        bbox_to_anchor=(0.0, -0.22),
        ncol=4,
        frameon=False,
        handlelength=1.1,
        handleheight=0.9,
        columnspacing=1.0,
        borderaxespad=0.0,
    )
    _save(figure, output, "confirmation outcome of every confirmation execution")
