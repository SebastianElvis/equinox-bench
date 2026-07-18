from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from pydantic import Field

from .models import StrictModel
from .statistics import Observation, hierarchical_bootstrap_ci, mean_pass_at_1


class RunRecord(StrictModel):
    task_id: str
    lineage_id: str
    run_seed: int
    passed: bool
    domain: str
    provenance_kind: str
    difficulty: str
    has_liveness: bool
    mode: str
    weak_memory: bool = False
    metrics: dict[str, float | int | bool | None] = Field(default_factory=dict)


def load_jsonl(path: Path) -> list[RunRecord]:
    records: list[RunRecord] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                records.append(RunRecord.model_validate_json(line))
            except Exception as exc:
                raise ValueError(f"invalid JSONL record at line {number}: {exc}") from exc
    if not records:
        raise ValueError("result file is empty")
    return records


def summarize(records: list[RunRecord], bootstrap_replicates: int = 10_000) -> dict:
    observations = [
        Observation(record.lineage_id, record.run_seed, record.passed)
        for record in records
    ]
    low, high = hierarchical_bootstrap_ci(
        observations,
        replicates=bootstrap_replicates,
        seed=20260717,
    )
    by_task: dict[str, list[RunRecord]] = defaultdict(list)
    for record in records:
        by_task[record.task_id].append(record)
    verified_tasks = [
        values
        for values in by_task.values()
        if len({value.run_seed for value in values}) == 3
    ]
    pass_at_3 = (
        sum(any(value.passed for value in values) for values in verified_tasks)
        / len(verified_tasks)
        if verified_tasks
        else None
    )

    def breakdown(field: str) -> dict[str, float]:
        groups: dict[str, list[bool]] = defaultdict(list)
        for record in records:
            groups[str(getattr(record, field))].append(record.passed)
        return {
            name: sum(values) / len(values)
            for name, values in sorted(groups.items())
        }

    return {
        "record_count": len(records),
        "task_count": len(by_task),
        "verified_three_run_task_count": len(verified_tasks),
        "mean_pass_at_1": mean_pass_at_1(observations),
        "pass_at_3": pass_at_3,
        "hierarchical_bootstrap_95_ci": [low, high],
        "breakdowns": {
            field: breakdown(field)
            for field in (
                "domain",
                "provenance_kind",
                "difficulty",
                "has_liveness",
                "mode",
                "weak_memory",
            )
        },
    }


def summarize_jsonl(path: Path, bootstrap_replicates: int = 10_000) -> str:
    return json.dumps(
        summarize(load_jsonl(path), bootstrap_replicates),
        indent=2,
        sort_keys=True,
    ) + "\n"

