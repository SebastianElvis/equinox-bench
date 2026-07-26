"""Read the public half of a task package.

The agent sees only what this module returns. The source record, the title,
and the private evaluator data stay out of every value. Three call sites used
to derive the public interface separately and drifted apart, so the allowed
field list is stated once here.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import yaml

from ..executor import stage_agent_workspace

#: The manifest fields that an offline agent may observe.
PUBLIC_INTERFACE_FIELDS = (
    "schema_version",
    "prompt_version",
    "constants",
    "observable",
    "configurations",
    "allowed_modules",
    "has_liveness",
    "has_fault_model",
    "multiphase",
)


def read_manifest(task_root: Path) -> dict[str, Any]:
    """Read `task.yaml` as plain data."""

    return yaml.safe_load((task_root / "task.yaml").read_text(encoding="utf-8"))


def public_interface(task_root: Path) -> dict[str, Any]:
    """Return only the fields an offline agent may observe."""

    manifest = read_manifest(task_root)
    return {name: manifest[name] for name in PUBLIC_INTERFACE_FIELDS}


def public_interface_yaml(task_root: Path) -> str:
    return yaml.safe_dump(public_interface(task_root), sort_keys=False, width=100)


def prompt_text(task_root: Path) -> str:
    """Read the prompt. A private task title names the upstream protocol, so
    drop the title line for a private task."""

    text = (task_root / "prompt.md").read_text(encoding="utf-8")
    if read_manifest(task_root).get("split") == "private":
        lines = text.splitlines()
        if lines and lines[0].startswith("# "):
            lines = lines[1:]
            while lines and not lines[0].strip():
                lines.pop(0)
        text = "\n".join(lines).rstrip() + "\n"
    return text


def stage_public_task(task_root: Path, workspace: Path, tool_jar: Path) -> None:
    """Copy the public task and the shared tool surface into a workspace."""

    task_destination = workspace / "task"
    task_destination.mkdir(parents=True)
    (task_destination / "interface.yaml").write_text(
        public_interface_yaml(task_root), encoding="utf-8"
    )
    (task_destination / "prompt.md").write_text(
        prompt_text(task_root), encoding="utf-8"
    )
    shutil.copytree(task_root / "public", task_destination / "public")
    stage_agent_workspace(workspace, tool_jar)
