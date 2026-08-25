"""Validate and normalize each canonical public interface."""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

from tla_agent_bench.models import InterfaceRecord
from tla_agent_bench.task_package import TASK_INTERFACE

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "dataset" / "tasks"


def _render(record: dict) -> str:
    return yaml.safe_dump(record, sort_keys=False, width=100)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sync-interfaces")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)

    stale: list[str] = []
    failed: list[str] = []
    for package in sorted(item for item in TASKS.iterdir() if item.is_dir()):
        target = package / TASK_INTERFACE
        if not target.is_file():
            continue
        try:
            payload = yaml.safe_load(target.read_text(encoding="utf-8"))
            record = InterfaceRecord.model_validate(payload).model_dump(
                mode="json", exclude_defaults=True
            )
        except (ValueError, OSError, yaml.YAMLError) as error:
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
        print(f"interface: invalid record: {message}")
    if args.check and stale:
        print(f"interface: {len(stale)} stale record(s): {', '.join(stale)}")
    return 1 if failed or (stale and args.check) else 0


if __name__ == "__main__":
    raise SystemExit(main())
