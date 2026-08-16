#!/usr/bin/env python3
"""Synchronize task-declared dataset properties with committed records."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Sequence

import yaml


from tla_agent_bench.io import load_model
from tla_agent_bench.models import TaskSpec
from tla_agent_bench.task_package import package_root_from_manifest, task_manifests

from .build_metadata import derive_properties

ROOT = Path(__file__).resolve().parents[2]


# Match the current property block and the two retired property blocks. One run
# can then rewrite a manifest that still declares an old property set.
BLOCK = re.compile(
    r"(?m)^dataset_properties:\n"
    r"(?:  (?:source_record|bounded_execution|bounded_behavior_comparison|"
    r"task_definition|behavior_validation|evaluator_validation): [a-z_]+\n){3,6}"
)


def _render_block(manifest: Path) -> str:
    task = load_model(manifest, TaskSpec)
    observed = derive_properties(package_root_from_manifest(manifest), task)
    values = {
        name.value: observation.state.value
        for name, observation in observed.items()
    }
    payload = {"dataset_properties": values}
    return yaml.safe_dump(payload, sort_keys=False)


def synchronized_text(manifest: Path) -> str:
    current = manifest.read_text(encoding="utf-8")
    block = _render_block(manifest)
    if BLOCK.search(current):
        return BLOCK.sub(block, current)
    separator = "" if current.endswith("\n") else "\n"
    return current + separator + block


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    stale: list[Path] = []
    for manifest in task_manifests(ROOT / "dataset" / "tasks"):
        rendered = synchronized_text(manifest)
        if rendered == manifest.read_text(encoding="utf-8"):
            continue
        stale.append(manifest)
        if not args.check:
            manifest.write_text(rendered, encoding="utf-8")
    if stale:
        relative = [path.relative_to(ROOT).as_posix() for path in stale]
        if args.check:
            print(
                "task dataset properties are stale:\n" + "\n".join(relative),
                file=sys.stderr,
            )
            return 1
        print(f"updated dataset properties in {len(stale)} task manifests")
    else:
        print("task dataset properties are current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
