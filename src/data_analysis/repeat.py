"""Calculate repeated-attempt outcomes from the public run record."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


DEFAULT_MODELS = (
    "claude-opus-5",
    "claude-sonnet-5",
    "gpt-5.6-sol",
    "gpt-5.6-terra",
)


@dataclass(frozen=True)
class RepeatRobustnessSeries:
    """Hold pass multiplicity and stable rejection for one configuration."""

    name: str
    multiplicity: tuple[int, int, int, int]
    stable_zero_pass: int

    @property
    def zero_pass(self) -> int:
        """Return the number of groups with no successful attempt."""

        return self.multiplicity[0]


def _mapping(value: object, location: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"expected an object at {location}")
    return value


def _first_rejection(row: dict[str, Any]) -> str:
    if row.get("submission_valid") is not True:
        return "invalid submission"
    if row.get("evaluator_error") is not None:
        return "evaluator error"
    checks = _mapping(row.get("checks"), "run.checks")
    for check in (
        "package_build",
        "execution",
        "multiple_state",
        "required_behavior",
        "extra_behavior",
    ):
        if checks.get(check) != "pass":
            return check
    if row.get("budget_compliant") is not True:
        return "accounting limit"
    return "pass"


def validate_pass3_groups(
    grouped: dict[str, list[dict[str, Any]]], models: tuple[str, ...]
) -> None:
    """Require one complete pass@3 matrix for each present configuration."""

    expected_tasks: set[str] | None = None
    for model in models:
        rows = grouped.get(model)
        if not rows:
            continue
        by_task: dict[str, list[dict[str, Any]]] = {}
        for row in rows:
            task = row.get("task")
            if not isinstance(task, str) or not task:
                raise ValueError(f"expected a task name for {model}")
            by_task.setdefault(task, []).append(row)
        tasks = set(by_task)
        if expected_tasks is None:
            expected_tasks = tasks
        elif tasks != expected_tasks:
            raise ValueError("each model must use the same task set")
        if {len(attempts) for attempts in by_task.values()} != {3}:
            raise ValueError(f"{model} must have three attempts for each task")


def parse_repeat_robustness(
    payload: object,
    models: tuple[str, ...] = DEFAULT_MODELS,
) -> list[RepeatRobustnessSeries]:
    """Calculate pass multiplicity and stable rejection by configuration."""

    root = _mapping(payload, "runs")
    raw_rows = root.get("runs")
    if not isinstance(raw_rows, list) or not raw_rows:
        raise ValueError("expected a nonempty list at runs.runs")
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for raw_row in raw_rows:
        row = _mapping(raw_row, "runs.runs item")
        model = str(row.get("model"))
        if model not in models:
            raise ValueError(f"unexpected model in run record: {model}")
        grouped.setdefault((model, str(row.get("task"))), []).append(row)

    by_model: dict[str, list[dict[str, Any]]] = {}
    for (model, _), rows in grouped.items():
        by_model.setdefault(model, []).extend(rows)
    validate_pass3_groups(by_model, models)

    output = []
    for model in models:
        groups = [
            eligible
            for (name, _), rows in grouped.items()
            if name == model
            and len(
                eligible := [
                    row
                    for row in rows
                    if row.get("eligible_for_official_score") is not False
                ]
            )
            == 3
            and len({int(row.get("seed") or 0) for row in eligible}) == 3
        ]
        if not groups:
            continue
        multiplicity = tuple(
            sum(
                sum(row.get("official_pass") is True for row in rows) == passes
                for rows in groups
            )
            for passes in range(4)
        )
        zero_groups = [
            rows
            for rows in groups
            if not any(row.get("official_pass") is True for row in rows)
        ]
        stable = sum(
            len({_first_rejection(row) for row in rows}) == 1
            for rows in zero_groups
        )
        output.append(
            RepeatRobustnessSeries(
                name=model,
                multiplicity=multiplicity,
                stable_zero_pass=stable,
            )
        )
    return output
