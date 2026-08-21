"""Validate public prompt and interface agreement for scored tasks."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from tla_agent_bench.models import DatasetPropertyState

from .anonymize_scored_interface import validate_public_prompt_interface
from .interfaces import source_declaration_names


ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "dataset" / "tasks"
METADATA = ROOT / "dataset" / "metadata.yaml"


def evaluation_task_ids(metadata_path: Path | None = None) -> set[str]:
    """Read the scored task selection from dataset metadata."""

    path = metadata_path or METADATA
    metadata = yaml.safe_load(path.read_text(encoding="utf-8"))
    return {
        str(item["task_id"])
        for item in metadata["tasks"]
        if item["properties"]["bounded_execution"]["state"]
        == DatasetPropertyState.SATISFIED.value
        and item["properties"]["task_definition"]["state"]
        == DatasetPropertyState.SATISFIED.value
    }


def validate_all(
    *,
    tasks_root: Path | None = None,
    task_ids: set[str] | None = None,
    metadata_path: Path | None = None,
) -> list[tuple[str, str]]:
    """Return count-safe failures for every scored task in task-ID order."""

    root = tasks_root or TASKS
    selected = (
        task_ids
        if task_ids is not None
        else evaluation_task_ids(metadata_path)
    )
    failures: list[tuple[str, str]] = []
    task_roots = {
        item.name: item for item in root.iterdir() if item.is_dir()
    }
    for task_id in sorted(selected - task_roots.keys()):
        failures.append((task_id, "selected task directory is missing"))
    for task_root in sorted(task_roots.values()):
        if task_root.name not in selected:
            continue
        try:
            source_names = source_declaration_names(task_root)
        except (KeyError, TypeError, ValueError, OSError, RuntimeError, yaml.YAMLError):
            failures.append((task_root.name, "source declaration scan failed"))
            continue
        try:
            validate_public_prompt_interface(task_root, source_names=source_names)
        except ValueError as error:
            failures.append((task_root.name, str(error)))
        except (KeyError, TypeError, OSError, yaml.YAMLError):
            failures.append((task_root.name, "public input validation failed"))
    return failures


def validate_selected(task_ids: set[str]) -> int:
    """Report count-safe failures for one fixed task selection."""

    failures = validate_all(task_ids=task_ids)
    for task_id, error in failures:
        print(f"public input: {task_id}: {error}")
    if failures:
        failed_ids = ", ".join(task_id for task_id, _ in failures)
        print(f"public input: {len(failures)} invalid task(s): {failed_ids}")
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    """Run the public-input release gate for all scored tasks."""

    parser = argparse.ArgumentParser(prog="validate-public-inputs")
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--plan",
        type=Path,
        help="read the fixed task set from a scored campaign plan",
    )
    args = parser.parse_args(argv)
    task_ids = None
    if args.plan is not None:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        task_ids = {str(task_id) for task_id in plan["task_ids"]}
    return validate_selected(
        task_ids if task_ids is not None else evaluation_task_ids()
    )


if __name__ == "__main__":
    raise SystemExit(main())
