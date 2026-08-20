"""Group pass@k task units by the protocol family of the task.

RQ2 asks which protocols the agents fail. Both the macro file and the family
figure read this grouping, so one module owns it and the two cannot disagree.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tla_agent_bench.models import CATEGORY_LABELS

#: The reader-facing name of each protocol family, under the identifier that a
#: run record carries. The package owns the names, so the appendix tables and
#: the figure name one family the same way.
FAMILY_LABELS = {
    category.value: label for category, label in CATEGORY_LABELS.items()
}


@dataclass(frozen=True)
class Family:
    """One protocol family, over one pass@k unit per model and task."""

    label: str
    tasks: int
    solved_groups: int
    groups: int
    attempts: int
    attempts_per_group: int
    solved_by_model: dict[str, int]
    groups_by_model: dict[str, int]

    @property
    def rate_percent(self) -> float:
        return 100 * self.solved_groups / self.groups

    def model_rate_percent(self, model: str) -> float:
        return 100 * self.solved_by_model[model] / self.groups_by_model[model]


def protocol_families(rows: list[dict[str, Any]], models: tuple[str, ...]) -> list[Family]:
    """Return one record for each family, in rising pass@k order.

    A rising order lets a reader read the hardest families off the bottom of
    the figure and the last rows of a table.
    """

    grouped: dict[str, dict[str, Any]] = {}
    for row in rows:
        family = str(row.get("category"))
        if family not in FAMILY_LABELS:
            raise ValueError(f"unexpected protocol family: {family}")
        model = str(row.get("model"))
        if model not in models:
            raise ValueError(f"unexpected model in run record: {model}")
        counts = grouped.setdefault(
            family,
            {
                "tasks": set(),
                "groups": {},
            },
        )
        task = str(row.get("task"))
        counts["tasks"].add(task)
        counts["groups"].setdefault((model, task), []).append(row)

    families = []
    for family, counts in grouped.items():
        tasks = counts["tasks"]
        planned_groups = counts["groups"]
        for (model, task), attempt_rows in planned_groups.items():
            seeds = {int(row.get("seed") or 0) for row in attempt_rows}
            if len(seeds) != len(attempt_rows):
                raise ValueError(f"{model} repeats a run seed on {task}")
        group_sizes = {len(attempt_rows) for attempt_rows in planned_groups.values()}
        if len(group_sizes) != 1:
            raise ValueError(
                f"protocol family {family} has unequal attempt counts"
            )
        attempts_per_group = group_sizes.pop()
        groups = {
            identity: eligible
            for identity, attempt_rows in planned_groups.items()
            if len(
                eligible := [
                    row
                    for row in attempt_rows
                    if row.get("eligible_for_official_score") is not False
                ]
            )
            == attempts_per_group
        }
        solved_by_model = {
            model: sum(
                any(row.get("official_pass") is True for row in attempt_rows)
                for (group_model, _), attempt_rows in groups.items()
                if group_model == model
            )
            for model in models
        }
        groups_by_model = {
            model: sum(group_model == model for group_model, _ in groups)
            for model in models
        }
        families.append(
            Family(
                label=FAMILY_LABELS[family],
                tasks=len(tasks),
                solved_groups=sum(solved_by_model.values()),
                groups=sum(groups_by_model.values()),
                attempts=sum(len(attempt_rows) for attempt_rows in groups.values()),
                attempts_per_group=attempts_per_group,
                solved_by_model=solved_by_model,
                groups_by_model=groups_by_model,
            )
        )
    return sorted(families, key=lambda family: (family.rate_percent, family.label))
