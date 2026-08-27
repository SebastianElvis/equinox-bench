"""Render the paper figures from the audited public records.

One module holds the artwork, because the three figures share a type face, a
palette, and a marker for each configuration. A reader carries one key from the
effectiveness figure to the family and overlap figures.

`families` keeps the protocol-family grouping instead of this module, because
the macro generator reads that grouping and must not need matplotlib.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("pdf")

from matplotlib import pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402
from matplotlib.ticker import FuncFormatter, MaxNLocator  # noqa: E402

from .families import Family, protocol_families  # noqa: E402
from .outcomes import five_check_pass  # noqa: E402
from .repeat import (  # noqa: E402
    RepeatRobustnessSeries,
    parse_repeat_robustness,
    validate_pass3_groups,
)


#: One color and one marker for each configuration. Every generated figure reads this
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
    "claude-opus-5": "Opus",
    "claude-sonnet-5": "Sonnet",
    "gpt-5.6-sol": "Sol",
    "gpt-5.6-terra": "Terra",
    "zai-coding-plan/glm-5.3": "GLM-5.3 + OpenCode",
}
CONFIGURATION_LABELS = {
    "claude-opus-5": "Claude Opus 5 + Claude Code",
    "claude-sonnet-5": "Claude Sonnet 5 + Claude Code",
    "gpt-5.6-sol": "GPT-5.6 Sol + Codex",
    "gpt-5.6-terra": "GPT-5.6 Terra + Codex",
    "zai-coding-plan/glm-5.3": "GLM-5.3 + OpenCode",
}
MODEL_LABELS = {
    "claude-opus-5": "Claude Opus 5",
    "claude-sonnet-5": "Claude Sonnet 5",
    "gpt-5.6-sol": "GPT-5.6 Sol",
    "gpt-5.6-terra": "GPT-5.6 Terra",
    "zai-coding-plan/glm-5.3": "GLM-5.3",
}

# Draft figures need all four configurations before the Claude records arrive.
# These mappings keep every placeholder deterministic and visibly marked.
DRAFT_CLAUDE_SOURCES = {
    "claude-opus-5": ("gpt-5.6-sol", 0.85),
    "claude-sonnet-5": ("gpt-5.6-terra", 0.90),
}

#: The label of each effectiveness point sits at this offset and alignment.
#: Sonnet and Terra are close, so their labels extend away from each other.
ANNOTATIONS = {
    "claude-opus-5": (-6, 0, "right", "center"),
    "claude-sonnet-5": (6, 2, "left", "bottom"),
    "gpt-5.6-sol": (6, -4, "left", "top"),
    "gpt-5.6-terra": (-6, -2, "right", "top"),
    "zai-coding-plan/glm-5.3": (6, -5, "left", "top"),
}

#: A vertical offset separates the agent marks of one family. The family axis is
#: categorical, so the offset displaces no value.
ROW_DODGE = 0.17

RANGE_COLOR = "#C4C4C0"

#: Every panel is saved at the width that the paper includes it at, so LaTeX
#: scales no figure and one type size means the same thing in all of them.
#: `\\textwidth` is 455.24pt and `\\columnwidth` is 219.12pt, and an RQ1 panel
#: holds 0.48 of the text width. Both targets round to this value in inches.
PANEL_WIDTH = 3.04

#: Every figure uses one type face, one ink, one rule weight, and one size for
#: each role: an axis label, a tick label, and an in-figure note. STIX carries
#: the metrics of the Times face that the paper body uses.
FIGURE_STYLE = {
    "font.family": "serif",
    "font.serif": ["STIXGeneral", "Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 7,
    "axes.labelsize": 8,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "axes.labelcolor": "#55554F",
    "axes.edgecolor": "#A0A09B",
    "axes.linewidth": 0.5,
    "xtick.color": "#55554F",
    "ytick.color": "#55554F",
    "pdf.fonttype": 42,
}


def _apply_style(axis: Any) -> None:
    axis.grid(color="#D9D9D6", linewidth=0.5)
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


def _mark_draft(figure: Any, enabled: bool) -> None:
    """Mark a figure that contains synthetic Claude values."""

    if enabled:
        figure.text(
            0.5,
            0.01,
            "TODO: synthetic Claude data",
            color="#B22222",
            fontsize=6.2,
            weight="bold",
            ha="center",
            va="bottom",
        )


def add_draft_claude_placeholders(payload: object) -> dict[str, Any]:
    """Add deterministic Claude placeholder rows to a Codex run record."""

    root = deepcopy(_mapping(payload, "runs"))
    raw_rows = root.get("runs")
    if not isinstance(raw_rows, list):
        raise ValueError("expected a list at runs.runs")
    rows = [_mapping(row, "runs.runs item") for row in raw_rows]
    models = {str(row.get("model")) for row in rows}
    if models & set(DRAFT_CLAUDE_SOURCES):
        raise ValueError("the run record already contains Claude rows")
    if models != {source for source, _ in DRAFT_CLAUDE_SOURCES.values()}:
        raise ValueError("draft Claude placeholders require the two Codex models")

    placeholders: list[dict[str, Any]] = []
    for target, (source, token_scale) in DRAFT_CLAUDE_SOURCES.items():
        for row in rows:
            if row.get("model") != source:
                continue
            copy = deepcopy(row)
            copy["model"] = target
            copy["tokens_used"] = max(
                1,
                round(
                    token_scale
                    * _number(row.get("tokens_used"), f"runs.{source}.tokens_used")
                ),
            )
            copy["draft_claude_placeholder"] = True
            placeholders.append(copy)
    root["runs"] = rows + placeholders
    root["draft_claude_placeholders"] = True
    return root


@dataclass(frozen=True)
class PlotPoint:
    """One configuration in the effectiveness and efficiency plane."""

    name: str
    solve_rate_percent: float
    successful_runs_per_million_tokens: float
    #: The attempt count of one group, and the number of groups the rate
    #: covers. The axis label states both, so a reader knows the unit.
    reported_k: int = 1
    task_count: int = 0


def _mapping(value: object, location: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"expected an object at {location}")
    return value


def _count(value: object, location: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"expected a nonnegative integer at {location}")
    return value


def _number(value: object, location: str) -> float:
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not math.isfinite(value)
    ):
        raise ValueError(f"expected a finite number at {location}")
    return float(value)


def _validate_reported_metric(
    record: dict[str, Any],
    key: str,
    expected: float,
    location: str,
) -> None:
    reported = _number(record.get(key), f"{location}.{key}")
    if not math.isclose(reported, expected, rel_tol=1e-12, abs_tol=1e-12):
        raise ValueError(
            f"inconsistent {location}.{key}: expected {expected}, got {reported}"
        )


def _parse_record(record: object, location: str) -> tuple[int, int, float]:
    value = _mapping(record, location)
    eligible = _count(value.get("eligible"), f"{location}.eligible")
    passed = _count(value.get("passed"), f"{location}.passed")
    if eligible == 0:
        raise ValueError(f"expected a positive eligible count at {location}.eligible")
    if passed > eligible:
        raise ValueError(f"passed exceeds eligible at {location}")

    total_tokens = _number(
        value.get("total_tokens"),
        f"{location}.total_tokens",
    )
    if total_tokens <= 0:
        raise ValueError(
            f"expected a positive token total at {location}.resources.total_tokens"
        )

    rate = passed / eligible
    efficiency = 1_000_000 * passed / total_tokens
    _validate_reported_metric(value, "rate", rate, location)
    _validate_reported_metric(
        value,
        "successful_runs_per_million_tokens",
        efficiency,
        location,
    )
    return eligible, passed, total_tokens


def _parse_by_agent(
    by_agent: object,
    location: str,
) -> list[PlotPoint]:
    """Validate one all-task record for each configuration."""

    records = _mapping(by_agent, location)
    actual_agents = set(records)
    extra = sorted(actual_agents - set(AGENT_STYLES))
    if not actual_agents or extra:
        raise ValueError(f"unexpected agent set: extra={extra}")

    points: list[PlotPoint] = []
    for name in AGENT_STYLES:
        if name not in records:
            continue
        eligible, passed, tokens = _parse_record(
            records[name],
            f"{location}.{name}",
        )
        points.append(
            PlotPoint(
                name=name,
                solve_rate_percent=100 * passed / eligible,
                successful_runs_per_million_tokens=1_000_000 * passed / tokens,
            )
        )

    return points


def parse_findings(payload: object) -> list[PlotPoint]:
    """Validate the all-task findings and recompute all plot coordinates."""

    findings = _mapping(payload, "findings")
    root = _mapping(
        findings.get("all_task_effectiveness_efficiency"),
        "findings.all_task_effectiveness_efficiency",
    )
    return _parse_by_agent(
        root.get("by_model"),
        "findings.all_task_effectiveness_efficiency.by_model",
    )


def parse_summary(payload: object) -> list[PlotPoint]:
    """Read the same all-task values from a legacy summary record."""

    summary = _mapping(payload, "summary")
    raw_by_agent = _mapping(summary.get("by_agent"), "summary.by_agent")
    by_agent: dict[str, dict[str, object]] = {}
    for name, raw_record in raw_by_agent.items():
        record = _mapping(raw_record, f"summary.by_agent.{name}")
        resources = _mapping(
            record.get("resources"),
            f"summary.by_agent.{name}.resources",
        )
        by_agent[name] = {
            "eligible": record.get("eligible"),
            "passed": record.get("passed"),
            "rate": record.get("rate"),
            "total_tokens": resources.get("total_tokens"),
            "successful_runs_per_million_tokens": resources.get(
                "successful_runs_per_million_tokens"
            ),
        }
    return _parse_by_agent(by_agent, "summary.by_agent")


def parse_effectiveness_runs(payload: object) -> list[PlotPoint]:
    """Calculate pass@k from planned groups and cost from eligible runs."""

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
        # Token efficiency still counts attempts, because tokens are spent per
        # attempt.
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
        eligible_rows = [
            row
            for row in rows
            if row.get("eligible_for_official_score") is not False
        ]
        passed = sum(five_check_pass(row) for row in eligible_rows)
        tokens = sum(
            _number(row.get("tokens_used"), f"runs.{model}.tokens_used")
            for row in eligible_rows
        )
        if tokens <= 0:
            raise ValueError(f"expected a positive token total for {model}")
        points.append(
            PlotPoint(
                name=model,
                solve_rate_percent=100 * solved / len(complete),
                successful_runs_per_million_tokens=1_000_000 * passed / tokens,
                reported_k=attempt_count,
                task_count=len(complete),
            )
        )
    return points


def read_json(path: Path, label: str) -> object:
    """Read one JSON record with a stable error message."""

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read {label} {path}: {error}") from error


def read_findings(
    path: Path,
    *,
    legacy_summary: Path | None = None,
) -> list[PlotPoint]:
    """Read audited findings or an old all-task summary for a preview."""

    payload = read_json(path, "task-mix findings")
    findings = _mapping(payload, "findings")
    if isinstance(findings.get("all_task_effectiveness_efficiency"), dict):
        return parse_findings(findings)
    if legacy_summary is None:
        return parse_findings(findings)
    return parse_summary(read_json(legacy_summary, "evaluation summary"))


def render_effectiveness(
    points: list[PlotPoint], output: Path, *, draft_claude: bool = False
) -> None:
    """Write the one-column effectiveness and efficiency figure."""

    plt.rcParams.update(FIGURE_STYLE)
    figure, axis = plt.subplots(figsize=(PANEL_WIDTH, 2.10))
    figure.subplots_adjust(left=0.155, right=0.97, bottom=0.215, top=0.97)

    x_values = [point.solve_rate_percent for point in points]
    y_values = [point.successful_runs_per_million_tokens for point in points]
    x_span = max(x_values) - min(x_values)
    y_span = max(y_values) - min(y_values)
    x_pad = max(4.0, 0.25 * x_span)
    y_pad = max(0.5, 0.25 * y_span)
    axis.set_xlim(
        max(0.0, min(x_values) - x_pad),
        min(100.0, max(x_values) + x_pad),
    )
    axis.set_ylim(max(0.0, min(y_values) - y_pad), max(y_values) + y_pad)
    axis.xaxis.set_major_locator(MaxNLocator(nbins=5))
    axis.yaxis.set_major_locator(MaxNLocator(nbins=6))
    axis.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.0f}%"))
    _apply_style(axis)
    axis.set_xlabel(
        f"Pass@{points[0].reported_k} over {points[0].task_count} planned tasks"
    )
    axis.set_ylabel("Equivalence passes per million tokens")

    # Both axes improve upward, so one arrow in the empty upper-left corner
    # gives the reading direction and the caption does not have to state it.
    axis.annotate(
        "",
        xy=(0.27, 0.84),
        xytext=(0.06, 0.63),
        xycoords="axes fraction",
        textcoords="axes fraction",
        arrowprops={
            "arrowstyle": "-|>",
            "color": RANGE_COLOR,
            "linewidth": 0.9,
            "shrinkA": 0,
            "shrinkB": 0,
        },
    )
    axis.text(
        0.30,
        0.83,
        "better",
        transform=axis.transAxes,
        color="#55554F",
        style="italic",
        ha="left",
        va="bottom",
    )

    for point in points:
        color, marker = AGENT_STYLES[point.name]
        axis.scatter(
            point.solve_rate_percent,
            point.successful_runs_per_million_tokens,
            s=38,
            marker=marker,
            color=color,
            edgecolor="white",
            linewidth=0.7,
            zorder=3,
        )
        x_offset, y_offset, horizontal, vertical = ANNOTATIONS[point.name]
        axis.annotate(
            AGENT_LABELS[point.name],
            (
                point.solve_rate_percent,
                point.successful_runs_per_million_tokens,
            ),
            xytext=(x_offset, y_offset),
            textcoords="offset points",
            color=color,
            family="monospace",
            ha=horizontal,
            va=vertical,
        )

    _mark_draft(figure, draft_claude)
    _save(figure, output, "Effectiveness and token efficiency on all planned tasks")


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
    """Collect the configurations that solve each planned task group."""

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
    columns: list[OverlapColumn], output: Path, *, draft_claude: bool = False
) -> None:
    """Write the one-column figure of which tasks each configuration passes."""

    if not columns:
        raise ValueError("expected at least one passed task")

    plt.rcParams.update(FIGURE_STYLE)
    figure, axis = plt.subplots(figsize=(PANEL_WIDTH, 2.45))
    figure.subplots_adjust(left=0.52, right=0.985, bottom=0.185, top=0.72)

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
            color="#D9D9D6",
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
            label=CONFIGURATION_LABELS[name],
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
                axis.axvline(start - 0.5, color="#D9D9D6", linewidth=0.5, zorder=1)
            ticks.append((start + index - 1) / 2)
            labels.append(str(len(columns[start].passers)))
            start = index

    axis.set_xticks(ticks)
    axis.set_xticklabels(labels)
    axis.set_yticks(range(len(rows)))
    axis.set_yticklabels(
        [
            f"{AGENT_LABELS[name]} ({sum(name in column.passers for column in columns)})"
            for name in reversed(rows)
        ],
        family="monospace",
    )
    axis.set_xlim(-0.8, len(columns) - 0.2)
    axis.set_ylim(-0.6, len(rows) - 0.4)
    _apply_style(axis)
    axis.grid(visible=False)
    axis.set_xlabel("Configurations that solve this task")
    axis.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 0.735),
        bbox_transform=figure.transFigure,
        ncol=2,
        frameon=False,
        fontsize=6,
        handlelength=1.0,
        handletextpad=0.3,
        columnspacing=0.5,
        borderaxespad=0.0,
    )

    _mark_draft(figure, draft_claude)
    _save(figure, output, "Which tasks each configuration passes")


def render_families(
    rows: list[Family], output: Path, *, draft_claude: bool = False
) -> None:
    """Write the one-column protocol-family figure."""

    plt.rcParams.update(FIGURE_STYLE)
    figure, axis = plt.subplots(figsize=(PANEL_WIDTH, 2.45))
    figure.subplots_adjust(left=0.455, right=0.97, bottom=0.185, top=0.97)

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
    _mark_draft(figure, draft_claude)
    _save(figure, output, "Pass@k by protocol family")


@dataclass(frozen=True)
class CheckSurvivalSeries:
    """Hold one configuration's cumulative check-survival rates."""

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
    """Calculate cumulative check survival for each configuration."""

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
    *,
    draft_claude: bool = False,
) -> None:
    """Write the per-configuration check-survival figure."""

    if not series:
        raise ValueError("expected at least one check-survival series")
    plt.rcParams.update(FIGURE_STYLE)
    figure, (upper_axis, lower_axis) = plt.subplots(
        2,
        1,
        figsize=(PANEL_WIDTH, 2.10),
        sharex=True,
        gridspec_kw={"height_ratios": (4, 5), "hspace": 0.42},
    )
    figure.subplots_adjust(left=0.17, right=0.98, bottom=0.25, top=0.78)
    positions = list(range(len(CHECK_SURVIVAL_LABELS)))
    for record in series:
        color, marker = AGENT_STYLES[record.name]
        for axis in (upper_axis, lower_axis):
            axis.plot(
                positions,
                record.rates,
                color=color,
                marker=marker,
                markersize=4,
                linewidth=1.0,
                label=MODEL_LABELS[record.name],
            )

    upper_axis.set_ylim(60, 85)
    upper_axis.set_yticks((60, 65, 70, 75, 80, 85))
    lower_axis.set_ylim(15, 40)
    lower_axis.set_yticks((15, 20, 25, 30, 35, 40))
    lower_axis.set_xticks(
        positions, CHECK_SURVIVAL_LABELS, rotation=25, ha="right"
    )
    for axis in (upper_axis, lower_axis):
        axis.yaxis.set_major_formatter(
            FuncFormatter(lambda value, _: f"{value:.0f}%")
        )
        _apply_style(axis)
        axis.grid(axis="x", visible=False)
    upper_axis.spines["bottom"].set_visible(False)
    lower_axis.spines["top"].set_visible(False)
    upper_axis.tick_params(axis="x", which="both", bottom=False)
    figure.supylabel(
        "Eligible attempts that pass",
        x=0.015,
        color=FIGURE_STYLE["axes.labelcolor"],
        fontsize=FIGURE_STYLE["axes.labelsize"],
    )

    break_size = 0.025
    break_style = {
        "color": FIGURE_STYLE["axes.edgecolor"],
        "clip_on": False,
        "linewidth": 0.8,
    }
    for x_position in (0, 1):
        upper_axis.plot(
            (x_position - break_size, x_position + break_size),
            (-break_size, break_size),
            transform=upper_axis.transAxes,
            **break_style,
        )
        lower_axis.plot(
            (x_position - break_size, x_position + break_size),
            (1 - break_size, 1 + break_size),
            transform=lower_axis.transAxes,
            **break_style,
        )
    break_center_y = (
        upper_axis.get_position().y0 + lower_axis.get_position().y1
    ) / 2
    break_band = Rectangle(
        (lower_axis.get_position().x0, lower_axis.get_position().y1),
        lower_axis.get_position().width,
        upper_axis.get_position().y0 - lower_axis.get_position().y1,
        transform=figure.transFigure,
        facecolor="white",
        edgecolor="#D9D9D6",
        hatch="//",
        linewidth=0,
        zorder=1,
    )
    figure.add_artist(break_band)
    figure.text(
        0.575,
        break_center_y,
        "40-60% omitted",
        color=FIGURE_STYLE["axes.labelcolor"],
        fontsize=5.5,
        ha="center",
        va="center",
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5},
        zorder=2,
    )
    upper_axis.legend(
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
    _mark_draft(figure, draft_claude)
    _save(figure, output, "Check survival by configuration")


def render_repeat_robustness(
    series: list[RepeatRobustnessSeries],
    output: Path,
    *,
    draft_claude: bool = False,
) -> None:
    """Write the repeated-attempt robustness figure."""

    if not series:
        raise ValueError("expected at least one robustness series")
    plt.rcParams.update(FIGURE_STYLE)
    figure, axes = plt.subplots(1, 2, figsize=(5.50, 1.95))
    figure.subplots_adjust(
        left=0.22, right=0.985, bottom=0.27, top=0.72, wspace=0.55
    )
    multiplicity_axis, stable_axis = axes
    positions = list(reversed(range(len(series))))
    left = [0] * len(series)
    segment_colors = ("#D9D9D6", "#9ECAE1", "#4292C6", "#08519C")
    for passes in range(4):
        values = [record.multiplicity[passes] for record in series]
        multiplicity_axis.barh(
            positions,
            values,
            left=left,
            height=0.58,
            color=segment_colors[passes],
            label=str(passes),
        )
        left = [start + value for start, value in zip(left, values)]
    multiplicity_axis.set_yticks(
        positions, [AGENT_LABELS[record.name] for record in series], family="monospace"
    )
    multiplicity_axis.set_xlabel("Agent–task groups")
    multiplicity_axis.set_title(
        "(a) Successful attempts in each group", loc="left", fontsize=8
    )
    multiplicity_axis.legend(
        title="Passes",
        ncol=4,
        frameon=False,
        loc="upper center",
        bbox_to_anchor=(0.39, 0.98),
        bbox_transform=figure.transFigure,
        handlelength=1.0,
        columnspacing=0.7,
        fontsize=6.2,
        title_fontsize=6.2,
    )
    _plain_bar_axis(multiplicity_axis)

    stable_rates = [
        100 * record.stable_zero_pass / record.zero_pass
        if record.zero_pass
        else 0
        for record in series
    ]
    stable_axis.barh(
        positions,
        stable_rates,
        height=0.58,
        color=[AGENT_STYLES[record.name][0] for record in series],
    )
    stable_axis.set_yticks(positions, ["" for _ in series])
    stable_axis.set_xlim(0, 100)
    stable_axis.xaxis.set_major_formatter(
        FuncFormatter(lambda value, _: f"{value:.0f}%")
    )
    stable_axis.set_xlabel("Zero-pass groups")
    stable_axis.set_title(
        "(b) Same first rejection in all attempts", loc="left", fontsize=8
    )
    for position, record in zip(positions, series):
        if record.zero_pass == 0:
            stable_axis.text(2, position, "N/A", va="center", fontsize=6.2)
    _plain_bar_axis(stable_axis)
    _mark_draft(figure, draft_claude)
    _save(figure, output, "Repeated-attempt robustness")


@dataclass(frozen=True)
class RQ3FigureData:
    """Hold the outcome of every RQ3 confirmation execution."""

    tasks: tuple[str, ...]
    outcomes: tuple[tuple[str, ...], ...]


#: The outcome classes, from the least progress to a pass, with the color and
#: the reader-facing label of each one. The darkest color marks a pass, so a
#: reader sees at once that no execution passes.
RQ3_OUTCOME_STYLES = (
    ("invalid submission", "#BDBDBD", "Invalid package"),
    ("evaluator error", "#969696", "Evaluator error"),
    ("build fails", "#DEEBF7", "Build fails"),
    ("execution fails", "#C6DBEF", "Execution fails"),
    ("both behavior checks fail", "#9ECAE1", "Both directions fail"),
    ("required-behavior check fails", "#6BAED6", "Omits required behaviour"),
    ("extra-behavior check fails", "#4292C6", "Admits extra behaviour"),
    ("pass", "#08306B", "Pass"),
)


def parse_rq3(payload: object) -> RQ3FigureData:
    """Read the focused repeated-execution result record."""

    root = _mapping(payload, "results")
    if root.get("schema_version") != "1.0":
        raise ValueError("the RQ3 repeat schema version is not 1.0")
    if root.get("kind") != "rq3_repeat_experiment_results":
        raise ValueError("expected an RQ3 repeat experiment result record")
    attempts = _count(
        root.get("confirmation_attempts"), "results.confirmation_attempts"
    )
    raw_tasks = root.get("tasks")
    if not isinstance(raw_tasks, list) or not raw_tasks:
        raise ValueError("expected a nonempty results.tasks list")

    known = {name for name, _, _ in RQ3_OUTCOME_STYLES}
    names, outcomes = [], []
    for index, raw_task in enumerate(raw_tasks):
        task = _mapping(raw_task, f"results.tasks[{index}]")
        row = task.get("confirmation_outcomes")
        if not isinstance(row, list) or len(row) != attempts:
            raise ValueError(f"results.tasks[{index}] does not cover the attempts")
        unknown = sorted({str(outcome) for outcome in row} - known)
        if unknown:
            raise ValueError(f"unexpected RQ3 outcome class: {unknown[0]}")
        names.append(str(task.get("task")))
        outcomes.append(tuple(str(outcome) for outcome in row))
    return RQ3FigureData(tasks=tuple(names), outcomes=tuple(outcomes))


def _plain_bar_axis(axis: Any) -> None:
    """Apply the common style for one horizontal bar panel."""

    _apply_style(axis)
    axis.spines["left"].set_visible(False)
    axis.tick_params(axis="y", length=0)
    axis.grid(axis="y", visible=False)


def render_rq3(data: RQ3FigureData, output: Path) -> None:
    """Show the outcome of every execution of every RQ3 task."""

    plt.rcParams.update(FIGURE_STYLE)
    attempts = len(data.outcomes[0])
    figure, axis = plt.subplots(figsize=(5.50, 2.55))
    figure.subplots_adjust(left=0.30, right=0.99, bottom=0.34, top=0.99)
    order = {name: index for index, (name, _, _) in enumerate(RQ3_OUTCOME_STYLES)}
    colors = [color for _, color, _ in RQ3_OUTCOME_STYLES]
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
        for name, color, label in RQ3_OUTCOME_STYLES
        if name == "pass" or any(name in row for row in data.outcomes)
    ]
    axis.legend(
        handles=[
            Patch(facecolor=color, label=label, edgecolor="none")
            for color, label in present
        ],
        loc="upper left",
        bbox_to_anchor=(0.0, -0.22),
        ncol=3,
        frameon=False,
        handlelength=1.1,
        handleheight=0.9,
        columnspacing=1.0,
        borderaxespad=0.0,
    )
    _save(figure, output, "RQ3 outcome of every confirmation execution")
