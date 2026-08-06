"""Group the planned attempts by the protocol family of the task.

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
    """One protocol family, over the planned attempts of every model."""

    label: str
    tasks: int
    passes: int
    runs: int
    passes_by_model: dict[str, int]
    runs_by_model: dict[str, int]

    @property
    def rate_percent(self) -> float:
        return 100 * self.passes / self.runs

    def model_rate_percent(self, model: str) -> float:
        return 100 * self.passes_by_model[model] / self.runs_by_model[model]


def protocol_families(rows: list[dict[str, Any]], models: tuple[str, ...]) -> list[Family]:
    """Return one record for each family, in rising order of pass rate.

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
                "runs": dict.fromkeys(models, 0),
                "passes": dict.fromkeys(models, 0),
            },
        )
        counts["tasks"].add(str(row.get("task")))
        counts["runs"][model] += 1
        counts["passes"][model] += row.get("official_pass") is True

    families = [
        Family(
            label=FAMILY_LABELS[family],
            tasks=len(counts["tasks"]),
            passes=sum(counts["passes"].values()),
            runs=sum(counts["runs"].values()),
            passes_by_model=dict(counts["passes"]),
            runs_by_model=dict(counts["runs"]),
        )
        for family, counts in grouped.items()
    ]
    return sorted(families, key=lambda family: (family.rate_percent, family.label))
