"""Refresh bounded-execution records for existing task packages."""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

from tla_agent_bench.run.scheduler import map_ordered
from tla_agent_bench.task_package import BOUNDED_EXECUTION, TASK_MANIFEST
from tla_agent_bench.tla.probe import (
    pinned_toolchain,
    smoke_task,
    source_execution_receipt,
)


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("task", type=Path, nargs="+")
    parser.add_argument("--jar", type=Path)
    # TLC parallelises inside one process, so these defaults use the machine
    # without starting a second process. Curator records still run in series,
    # because concurrent TLC processes contend for liveness and RMI resources.
    parser.add_argument("--timeout-seconds", type=int, default=600)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--max-heap-gb", type=int, default=48)
    # `docs/DATASET.md` keeps one TLC process as the default for a curator
    # record, because concurrent processes contend for local resources. Raise
    # this only with per-process workers and heap that the machine can hold at
    # the same time, or the runs slow each other down and a timeout stops
    # measuring the source.
    parser.add_argument("--jobs", type=int, default=1)


def run(args: argparse.Namespace) -> int:

    if args.jobs < 1:
        raise SystemExit("--jobs must be at least one")
    toolchain = pinned_toolchain(args.jar, max_heap_gb=args.max_heap_gb)

    def refresh(raw_task_root: Path) -> bool:
        task_root = raw_task_root.resolve()
        try:
            result = smoke_task(
                task_root / TASK_MANIFEST,
                toolchain,
                package_root=task_root,
                timeout_seconds=args.timeout_seconds,
                workers=args.workers,
            )
        except Exception as error:  # noqa: BLE001
            # One unusable package must not end a sweep over every other
            # package. Name the task and keep the stored record, so a later
            # run measures the source again after a repair.
            print(f"{task_root.name}: error: {error}", flush=True)
            return False
        record = task_root / BOUNDED_EXECUTION
        record.write_text(
            yaml.safe_dump(source_execution_receipt(result), sort_keys=False),
            encoding="utf-8",
        )
        task_passed = result["diagnostic_passed"] is True
        print(f"{task_root.name}: {'pass' if task_passed else 'fail'}", flush=True)
        return task_passed

    results = map_ordered(list(args.task), refresh, jobs=args.jobs)
    return 0 if all(results) else 2
