"""Canonical paths for one task package.

The package layout separates imported source, derived analysis, public task
input, and hidden evaluator data. Keep these paths in one module so the
runner, evaluator, curator, and reports cannot drift apart.
"""

from __future__ import annotations

from pathlib import Path


README = Path("README.md")
UPSTREAM = Path("upstream")
ANALYSIS = Path("analysis")
BOUNDED_EXECUTION = ANALYSIS / "bounded-execution.yaml"
BOUNDED_BEHAVIOR_COMPARISON = ANALYSIS / "bounded-behavior-comparison.yaml"

TASK_INPUT = Path("task-input")
TASK_PROMPT = TASK_INPUT / "prompt.md"
TASK_INTERFACE = TASK_INPUT / "interface.yaml"
TASK_CONFIGURATIONS = TASK_INPUT / "configurations"
TASK_FILES = TASK_INPUT / "files"

HIDDEN_EVAL_DATA = Path("hidden-eval-data")
TASK_MANIFEST = HIDDEN_EVAL_DATA / "manifest.yaml"
SOURCE_ADAPTER = HIDDEN_EVAL_DATA / "source-adapter.yaml"
BEHAVIOR_CONFIG = HIDDEN_EVAL_DATA / "behavior.cfg"


def package_root_from_manifest(manifest: Path) -> Path:
    """Return the package root for a canonical or standalone manifest path."""

    if (
        manifest.name == TASK_MANIFEST.name
        and manifest.parent.name == HIDDEN_EVAL_DATA.name
    ):
        return manifest.parent.parent
    return manifest.parent


def task_manifests(tasks_root: Path) -> list[Path]:
    """Yield canonical task manifests in task-ID order."""

    return sorted(tasks_root.glob(f"*/{TASK_MANIFEST.as_posix()}"))
