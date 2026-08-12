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
from statistics import median
from typing import Any

import matplotlib

matplotlib.use("pdf")

from matplotlib import pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, MaxNLocator  # noqa: E402

from .families import Family, protocol_families  # noqa: E402


#: One color and one marker for each agent. Every figure reads this map,
#: and `docs/assets/check-results.tex` repeats the four colors.
#:
#: The hue names the executor: blue for Claude Code, orange for Codex. The
#: lightness names the tier inside that executor: the dark color is the larger
#: model. The marker repeats the agent for a reader without color.
AGENT_STYLES = {
    "claude-opus-5": ("#08519C", "o"),
    "claude-sonnet-5": ("#6BAED6", "s"),
    "gpt-5.6-sol": ("#A63603", "^"),
    "gpt-5.6-terra": ("#FD8D3C", "D"),
}

#: The label of each effectiveness point sits at this offset and alignment.
ANNOTATIONS = {
    "claude-opus-5": (-6, 0, "right", "center"),
    "claude-sonnet-5": (6, 6, "left", "bottom"),
    "gpt-5.6-sol": (-6, -6, "right", "top"),
    "gpt-5.6-terra": (6, 0, "left", "center"),
}

#: A vertical offset separates the four agent marks of one family. The family axis is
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
        metadata={
            "Title": title,
            "Author": "TLA-AgentBench",
            "Creator": "src/data_analysis/figures.py",
            "CreationDate": None,
            "ModDate": None,
        },
    )
    plt.close(figure)


@dataclass(frozen=True)
class PlotPoint:
    """One agent in the effectiveness and efficiency plane."""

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
    """Validate one all-task record for each agent."""

    records = _mapping(by_agent, location)
    expected_agents = set(AGENT_STYLES)
    actual_agents = set(records)
    if actual_agents != expected_agents:
        missing = sorted(expected_agents - actual_agents)
        extra = sorted(actual_agents - expected_agents)
        raise ValueError(f"unexpected agent set: missing={missing}, extra={extra}")

    points: list[PlotPoint] = []
    for name in AGENT_STYLES:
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
    """Calculate plot coordinates from every planned run."""

    root = _mapping(payload, "runs")
    raw_rows = root.get("runs")
    if not isinstance(raw_rows, list):
        raise ValueError("expected a list at runs.runs")

    grouped: dict[str, list[dict[str, Any]]] = {
        model: [] for model in AGENT_STYLES
    }
    for raw_row in raw_rows:
        row = _mapping(raw_row, "runs.runs item")
        model = str(row.get("model"))
        if model not in grouped:
            raise ValueError(f"unexpected model in run record: {model}")
        grouped[model].append(row)

    counts = {len(rows) for rows in grouped.values()}
    if len(counts) != 1 or not counts or next(iter(counts)) == 0:
        raise ValueError("each model must have the same positive run count")

    points: list[PlotPoint] = []
    expected_tasks: set[str] | None = None
    expected_attempts: int | None = None
    for model in AGENT_STYLES:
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
        solved = sum(
            any(row.get("official_pass") is True for row in group)
            for group in groups.values()
        )
        passed = sum(row.get("official_pass") is True for row in rows)
        tokens = sum(
            _number(row.get("tokens_used"), f"runs.{model}.tokens_used")
            for row in rows
        )
        if tokens <= 0:
            raise ValueError(f"expected a positive token total for {model}")
        points.append(
            PlotPoint(
                name=model,
                solve_rate_percent=100 * solved / len(groups),
                successful_runs_per_million_tokens=1_000_000 * passed / tokens,
                reported_k=attempt_count,
                task_count=len(groups),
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


def render_effectiveness(points: list[PlotPoint], output: Path) -> None:
    """Write the one-column effectiveness and efficiency figure."""

    plt.rcParams.update(FIGURE_STYLE)
    figure, axis = plt.subplots(figsize=(PANEL_WIDTH, 2.10))
    figure.subplots_adjust(left=0.155, right=0.97, bottom=0.215, top=0.97)

    x_values = [point.solve_rate_percent for point in points]
    y_values = [point.successful_runs_per_million_tokens for point in points]
    x_span = max(x_values) - min(x_values)
    y_span = max(y_values) - min(y_values)
    x_pad = max(3.0, 0.25 * x_span)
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
        f"Pass@{points[0].reported_k} over {points[0].task_count} tasks"
    )
    axis.set_ylabel("Successful runs per million tokens")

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
            point.name,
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

    _save(figure, output, "Effectiveness and token efficiency on all planned tasks")


@dataclass(frozen=True)
class OverlapColumn:
    """One task, and the agents that pass all five gates on it."""

    task: str
    passers: frozenset[str]

    @property
    def order(self) -> tuple[Any, ...]:
        """Sort passed tasks first, then build a staircase, then by name."""

        members = tuple(name in self.passers for name in AGENT_STYLES)
        return (-len(self.passers), tuple(not member for member in members), self.task)


def parse_overlap_runs(payload: object) -> list[OverlapColumn]:
    """Collect the tasks that at least one agent passed.

    A task is one column. Only an official pass counts, so a task that only
    reaches a middle gate stays with the tasks that no agent passed.
    """

    root = _mapping(payload, "runs")
    raw_rows = root.get("runs")
    if not isinstance(raw_rows, list):
        raise ValueError("expected a list at runs.runs")

    passers: dict[str, set[str]] = {}
    for raw_row in raw_rows:
        row = _mapping(raw_row, "runs.runs item")
        model = str(row.get("model"))
        if model not in AGENT_STYLES:
            raise ValueError(f"unexpected model in run record: {model}")
        task = str(row.get("task"))
        group = passers.setdefault(task, set())
        if row.get("official_pass") is True:
            group.add(model)

    columns = [
        OverlapColumn(task=task, passers=frozenset(group))
        for task, group in passers.items()
        if group
    ]
    columns.sort(key=lambda column: column.order)
    return columns


def render_overlap(columns: list[OverlapColumn], output: Path) -> None:
    """Write the one-column figure of which tasks each agent passes."""

    if not columns:
        raise ValueError("expected at least one passed task")

    plt.rcParams.update(FIGURE_STYLE)
    figure, axis = plt.subplots(figsize=(PANEL_WIDTH, 1.22))
    figure.subplots_adjust(left=0.435, right=0.985, bottom=0.34, top=0.94)

    rows = list(AGENT_STYLES)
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
            zorder=3,
        )

    # One tick for each group of tasks with the same number of passes. The tick
    # names that number and the axis label reads it, so the group needs no
    # second row of counts.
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
            f"{name} ({sum(name in column.passers for column in columns)})"
            for name in reversed(rows)
        ],
        family="monospace",
    )
    axis.set_xlim(-0.8, len(columns) - 0.2)
    axis.set_ylim(-0.6, len(rows) - 0.4)
    _apply_style(axis)
    axis.grid(visible=False)
    axis.set_xlabel("AI agents that pass this task")

    _save(figure, output, "Which tasks each agent passes")


def render_families(rows: list[Family], output: Path) -> None:
    """Write the one-column protocol-family figure."""

    plt.rcParams.update(FIGURE_STYLE)
    figure, axis = plt.subplots(figsize=(PANEL_WIDTH, 2.45))
    figure.subplots_adjust(left=0.455, right=0.97, bottom=0.185, top=0.88)

    positions = list(range(len(rows)))
    offsets = {
        name: (index - (len(AGENT_STYLES) - 1) / 2) * ROW_DODGE
        for index, name in enumerate(AGENT_STYLES)
    }
    for position, row in zip(positions, rows):
        rates = [row.model_rate_percent(name) for name in AGENT_STYLES]
        axis.plot(
            [min(rates), max(rates)],
            [position, position],
            color=RANGE_COLOR,
            linewidth=0.8,
            solid_capstyle="round",
            zorder=1,
        )
    for name, (color, marker) in AGENT_STYLES.items():
        axis.scatter(
            [row.model_rate_percent(name) for row in rows],
            [position + offsets[name] for position in positions],
            s=15,
            marker=marker,
            color=color,
            edgecolor="white",
            linewidth=0.5,
            label=name,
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
            for name in AGENT_STYLES
        ),
    )
    axis.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.0f}%"))
    _apply_style(axis)
    axis.grid(axis="y", visible=False)
    attempts = {row.attempts_per_group for row in rows}
    if len(attempts) != 1:
        raise ValueError("protocol families do not use one attempt count")
    axis.set_xlabel(f"Pass@{attempts.pop()} inside the family")
    axis.legend(
        loc="lower left",
        bbox_to_anchor=(0.0, 1.0),
        ncol=2,
        frameon=False,
        handlelength=1.0,
        handletextpad=0.3,
        columnspacing=0.8,
        borderaxespad=0.0,
    )

    _save(figure, output, "Pass@k by protocol family")


@dataclass(frozen=True)
class RQ3FigureData:
    """Hold the token and behavior values for the RQ3 figure."""

    passed_median_tokens: float
    failed_median_tokens: float
    both_mismatch: int
    extra_only: int
    missing_only: int

    @property
    def behavior_failures(self) -> int:
        """Return the number of completed behavior failures."""

        return self.both_mismatch + self.extra_only + self.missing_only


def parse_rq3(payload: object) -> RQ3FigureData:
    """Read the token use and completed behavior failures."""

    root = _mapping(payload, "runs")
    raw_rows = root.get("runs")
    if not isinstance(raw_rows, list) or not raw_rows:
        raise ValueError("expected a nonempty list at runs.runs")
    rows = [_mapping(row, "runs.runs item") for row in raw_rows]
    passed = [row for row in rows if row.get("official_pass") is True]
    failed = [row for row in rows if row.get("official_pass") is not True]
    if not passed or not failed:
        raise ValueError("RQ3 requires both successful and failed attempts")

    def token_median(group: list[dict[str, Any]], label: str) -> float:
        return float(
            median(
                _number(row.get("tokens_used"), f"{label}.tokens_used")
                for row in group
            )
        )

    behavior_rows: list[dict[str, Any]] = []
    for row in rows:
        checks = _mapping(row.get("checks"), "run.checks")
        if (
            row.get("submission_valid") is True
            and row.get("evaluator_error") is None
            and all(
                checks.get(name) == "pass"
                for name in ("package_build", "execution", "multiple_state")
            )
            and not (
                checks.get("required_behavior") == "pass"
                and checks.get("extra_behavior") == "pass"
            )
        ):
            behavior_rows.append(row)

    both = extra = missing = 0
    for row in behavior_rows:
        checks = _mapping(row.get("checks"), "behavior run.checks")
        required_pass = checks.get("required_behavior") == "pass"
        extra_pass = checks.get("extra_behavior") == "pass"
        both += not required_pass and not extra_pass
        extra += required_pass and not extra_pass
        missing += not required_pass and extra_pass
    if both + extra + missing != len(behavior_rows):
        raise ValueError("the behavior failure groups do not cover the run set")

    return RQ3FigureData(
        passed_median_tokens=token_median(passed, "passed"),
        failed_median_tokens=token_median(failed, "failed"),
        both_mismatch=both,
        extra_only=extra,
        missing_only=missing,
    )


def _plain_bar_axis(axis: Any) -> None:
    """Apply the common style for one RQ3 panel."""

    _apply_style(axis)
    axis.spines["left"].set_visible(False)
    axis.tick_params(axis="y", length=0)
    axis.grid(axis="y", visible=False)


def _labelled_bar_limit(values: tuple[float, ...], label_offset: float) -> float:
    """Return an upper limit that leaves space for the largest bar label."""

    maximum = max(values, default=0.0)
    return max(1.0, maximum + label_offset + max(label_offset, maximum * 0.08))


def render_rq3(data: RQ3FigureData, output: Path) -> None:
    """Show why more tokens do not identify the missing capability."""

    plt.rcParams.update(FIGURE_STYLE)
    figure, axes = plt.subplots(2, 1, figsize=(PANEL_WIDTH, 2.70))
    figure.subplots_adjust(
        left=0.36, right=0.96, bottom=0.15, top=0.90, hspace=0.88
    )

    token_axis, behavior_axis = axes
    token_labels = ("Successful", "Failed")
    token_values = (
        data.passed_median_tokens / 1000,
        data.failed_median_tokens / 1000,
    )
    token_positions = (1, 0)
    token_axis.barh(
        token_positions,
        token_values,
        height=0.5,
        color=("#9ECAE1", "#08519C"),
        zorder=2,
    )
    for position, value in zip(token_positions, token_values):
        token_axis.text(
            value + 3,
            position,
            f"{value:.0f}k",
            fontsize=6.5,
            color="#22221F",
            va="center",
        )
    token_axis.set_yticks(token_positions, labels=token_labels)
    token_axis.set_xlim(0, _labelled_bar_limit(token_values, 3))
    token_axis.set_xlabel("Recorded tokens (thousands)")
    token_axis.set_title("(a) Median token use", loc="left", fontsize=8)
    _plain_bar_axis(token_axis)

    behavior_labels = (
        "Both errors",
        "Adds forbidden\nbehavior only",
        "Omits required\nbehavior only",
    )
    behavior_values = (data.both_mismatch, data.extra_only, data.missing_only)
    behavior_positions = (2, 1, 0)
    behavior_axis.barh(
        behavior_positions,
        behavior_values,
        height=0.5,
        color=("#08519C", "#9ECAE1", "#9ECAE1"),
        zorder=2,
    )
    for position, value in zip(behavior_positions, behavior_values):
        behavior_axis.text(
            value + 1.5,
            position,
            str(value),
            fontsize=6.5,
            color="#22221F",
            va="center",
        )
    behavior_axis.set_yticks(behavior_positions, labels=behavior_labels)
    behavior_axis.set_xlim(0, _labelled_bar_limit(behavior_values, 1.5))
    behavior_axis.set_xlabel(f"Solutions ({data.behavior_failures} failures)")
    behavior_axis.set_title("(b) Which behavior errors occur", loc="left", fontsize=8)
    _plain_bar_axis(behavior_axis)

    _save(figure, output, "Do failed agents need more budget or better checks?")
