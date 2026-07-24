#!/usr/bin/env python3
"""Synchronize task-declared dataset properties with committed evidence."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Sequence

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from build_task_property_registry import derive_properties  # noqa: E402
from tla_agent_bench.io import load_model  # noqa: E402
from tla_agent_bench.models import TaskSpec  # noqa: E402


BLOCK = re.compile(
    r"(?m)^dataset_properties:\n"
    r"(?:  (?:source_provenance|bounded_execution|task_definition|"
    r"semantic_validation|evaluator_validation): [a-z_]+\n){5}"
)


def _render_block(manifest: Path) -> str:
    task = load_model(manifest, TaskSpec)
    observed = derive_properties(manifest.parent, task)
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
    for manifest in sorted((ROOT / "tasks").glob("*/task.yaml")):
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
