"""Render the paper figures from the audited public records.

One module holds the artwork, because the two figures share a type face, a
palette, and a marker for each configuration. A reader carries one key from
Figure~2 to Figure~6.

`families` keeps the protocol-family grouping instead of this module, because
the macro generator reads that grouping and must not need matplotlib.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("pdf")

from matplotlib import pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, MaxNLocator  # noqa: E402

from .families import Family, protocol_families  # noqa: E402


#: One color and one marker for each configuration. Both figures read this map.
AGENT_STYLES = {
    "claude-opus-5": ("#2A78D6", "o"),
    "claude-sonnet-5": ("#008300", "s"),
    "gpt-5.6-sol": ("#4A3AA7", "^"),
    "gpt-5.6-terra": ("#E34948", "D"),
}

#: The label of each point in Figure~2 sits at this offset and alignment.
ANNOTATIONS = {
    "claude-opus-5": (-6, 0, "right", "center"),
    "claude-sonnet-5": (6, 6, "left", "bottom"),
    "gpt-5.6-sol": (-6, -6, "right", "top"),
    "gpt-5.6-terra": (6, 0, "left", "center"),
}

#: A vertical offset separates the four marks of one family in Figure~6. The
#: axis is categorical, so the offset displaces no value.
ROW_DODGE = 0.17

RANGE_COLOR = "#C4C4C0"

#: Every figure uses one type face, one ink, and one rule weight.
FIGURE_STYLE = {
    "font.family": "serif",
    "font.size": 8,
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
    axis.tick_params(width=0.5, labelsize=7)


def _save(figure: Any, output: Path, title: str) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(
        output,
        format="pdf",
        facecolor="white",
        bbox_inches="tight",
        pad_inches=0.02,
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
    """One configuration in the effectiveness and efficiency plane."""

    name: str
    solve_rate_percent: float
    successful_runs_per_million_tokens: float


AGENT_STYLES = {
    "claude-opus-5": ("#2A78D6", "o"),
    "claude-sonnet-5": ("#008300", "s"),
    "gpt-5.6-sol": ("#4A3AA7", "^"),
    "gpt-5.6-terra": ("#E34948", "D"),
}

ANNOTATIONS = {
    "claude-opus-5": (-6, 0, "right", "center"),
    "claude-sonnet-5": (6, 6, "left", "bottom"),
    "gpt-5.6-sol": (-6, -6, "right", "top"),
    "gpt-5.6-terra": (6, 0, "left", "center"),
}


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
    for model in AGENT_STYLES:
        rows = grouped[model]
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
                solve_rate_percent=100 * passed / len(rows),
                successful_runs_per_million_tokens=1_000_000 * passed / tokens,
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
    figure, axis = plt.subplots(figsize=(3.25, 2.5))
    figure.subplots_adjust(left=0.22, right=0.97, bottom=0.21, top=0.97)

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
    axis.set_xlabel("Pass rate over 118 planned attempts", fontsize=8)
    axis.set_ylabel("Successful runs per million tokens", fontsize=8)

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
            fontsize=6.5,
            family="monospace",
            ha=horizontal,
            va=vertical,
        )

    _save(figure, output, "Effectiveness and token efficiency on all planned tasks")


def render_families(rows: list[Family], output: Path) -> None:
    """Write the one-column protocol-family figure."""

    plt.rcParams.update(FIGURE_STYLE)
    figure, axis = plt.subplots(figsize=(3.25, 2.45))
    figure.subplots_adjust(left=0.47, right=0.97, bottom=0.15, top=0.90)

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
        [f"{row.label} ({row.tasks})" for row in rows], fontsize=6.5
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
    axis.set_xlabel("Pass rate of one configuration inside the family", fontsize=7)
    axis.legend(
        loc="lower right",
        bbox_to_anchor=(1.02, 1.0),
        ncol=2,
        frameon=False,
        fontsize=6,
        handlelength=1.0,
        handletextpad=0.3,
        columnspacing=0.8,
        borderaxespad=0.0,
    )

    _save(figure, output, "Pass rate by protocol family")
