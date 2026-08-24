"""Regenerate the observable interface of every task package.

An interface is a derived record, not a hand-written one. It states what the
pinned source declares, so the curator derives it from the semantic graph that
SANY builds. A hand edit drifts from the source and no check catches it, so
this generator owns the file.

`--check` reports a stale record instead of writing it.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

from tla_toolkit.semantics import SemanticsUnavailable
from tla_agent_bench.models import DatasetPropertyState, TaskSpec
from tla_agent_bench.task_package import TASK_INTERFACE, TASK_MANIFEST
from tla_dataset_curator.interfaces import derive_interface

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "dataset" / "tasks"


def _render(record: dict) -> str:
    return yaml.safe_dump(record, sort_keys=False)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sync-interfaces")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)

    stale: list[str] = []
    failed: list[str] = []
    for package in sorted(item for item in TASKS.iterdir() if item.is_dir()):
        # A manifest may declare the interface inline. That block names what a
        # candidate must expose, which is not always what the pinned source
        # declares, so a curator writes it. A generated file beside it would
        # take precedence and hide that decision.
        manifest_path = package / TASK_MANIFEST
        manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
        if isinstance(manifest, dict) and manifest.get("observable"):
            continue
        task = TaskSpec.model_validate(manifest)
        target = package / TASK_INTERFACE
        if (
            not target.is_file()
            and task.dataset_properties.task_definition
            is not DatasetPropertyState.SATISFIED
        ):
            continue
        try:
            record, _ = derive_interface(package)
        except (SemanticsUnavailable, ValueError, OSError) as error:
            # A package whose pinned source does not resolve cannot carry a
            # derived interface. Name it rather than write a partial record.
            failed.append(f"{package.name}: {error}")
            continue
        rendered = _render(record)
        if target.is_file() and target.read_text(encoding="utf-8") == rendered:
            continue
        if args.check:
            stale.append(package.name)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rendered, encoding="utf-8")

    for message in failed:
        print(f"interface: unresolved source: {message}")
    if args.check and stale:
        print(f"interface: {len(stale)} stale record(s): {', '.join(stale)}")
    return 1 if (stale and args.check) else 0


if __name__ == "__main__":
    raise SystemExit(main())
