#!/usr/bin/env python3
"""Read the generated per-task lifecycle registry."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Sequence

import yaml


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / "registry" / "semantic-readiness.yaml"
AXES = (
    "source_readiness",
    "simple_diagnostics",
    "source_diagnostic_disposition",
    "frontier_diagnostics",
    "mechanical_binding",
    "exact_source_identity",
    "calibration",
    "replacement",
)


def load_registry(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        raise ValueError(f"invalid task-state registry: {path}")
    return data


def compact_record(record: dict[str, Any]) -> dict[str, Any]:
    lifecycle = record["lifecycle"]
    return {
        "task_id": record["task_id"],
        "domain": record["domain"],
        "category": record["category"],
        **{axis: lifecycle[axis]["state"] for axis in AXES},
        "official_eligible": lifecycle["official_score"]["eligible"],
        "official_blockers": lifecycle["official_score"]["blockers"],
    }


def select_records(
    data: dict[str, Any],
    *,
    task_id: str | None = None,
    needs_replacement: bool = False,
    not_calibrated: bool = False,
) -> list[dict[str, Any]]:
    records = [
        record for record in data["tasks"] if record.get("scored") is True
    ]
    if task_id is not None:
        records = [record for record in records if record["task_id"] == task_id]
        if not records:
            raise ValueError(f"unknown scored task: {task_id}")
    if needs_replacement:
        records = [
            record
            for record in records
            if record["lifecycle"]["replacement"]["state"] == "search_required"
        ]
    if not_calibrated:
        records = [
            record
            for record in records
            if record["lifecycle"]["calibration"]["state"] != "accepted"
        ]
    return records


def render_table(records: list[dict[str, Any]]) -> str:
    columns = (
        "task_id",
        "source_readiness",
        "simple_diagnostics",
        "source_diagnostic_disposition",
        "mechanical_binding",
        "exact_source_identity",
        "calibration",
        "replacement",
        "official_eligible",
    )
    rows = [compact_record(record) for record in records]
    widths = {
        column: max(
            [len(column), *(len(str(row[column])) for row in rows)]
        )
        for column in columns
    }

    def line(row: dict[str, Any]) -> str:
        return "  ".join(
            str(row[column]).ljust(widths[column]) for column in columns
        ).rstrip()

    header = line({column: column for column in columns})
    separator = "  ".join("-" * widths[column] for column in columns)
    return "\n".join([header, separator, *(line(row) for row in rows)]) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Query generated lifecycle state for the 150 scored tasks."
    )
    parser.add_argument("task_id", nargs="?")
    parser.add_argument("--needs-replacement", action="store_true")
    parser.add_argument("--not-calibrated", action="store_true")
    parser.add_argument(
        "--format", choices=("table", "json", "yaml"), default="table"
    )
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    args = parser.parse_args(argv)

    data = load_registry(args.registry)
    records = select_records(
        data,
        task_id=args.task_id,
        needs_replacement=args.needs_replacement,
        not_calibrated=args.not_calibrated,
    )
    if args.format == "table":
        print(render_table(records), end="")
    else:
        compact = [compact_record(record) for record in records]
        if args.format == "json":
            print(json.dumps(compact, indent=2, sort_keys=True))
        else:
            print(yaml.safe_dump(compact, sort_keys=False), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
