"""Read the public half of a task package.

The agent sees only what this module returns. The source record, the title,
and the private evaluator data stay out of every value. Three call sites used
to derive the public interface separately and drifted apart, so the allowed
field list is stated once here. `tla_agent_bench.interface` states the
two-shape interface rule once, and this module reads it from there.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import yaml

from ..executor import stage_agent_workspace
from ..interface import declared_interface
from ..intake import validate_public_prompt_privacy
from ..task_package import (
    TASK_CONFIGURATIONS,
    TASK_FILES,
    TASK_MANIFEST,
    TASK_PROMPT,
)

#: The manifest fields that an offline agent may observe. A task declares only
#: some of them, so an absent field stays absent.
PUBLIC_INTERFACE_FIELDS = (
    "schema_version",
    "prompt_version",
    "constants",
    "configurations",
    "allowed_modules",
    "has_liveness",
    "has_fault_model",
    "multiphase",
)


def read_manifest(task_root: Path) -> dict[str, Any]:
    """Read the hidden task manifest as plain data."""

    return yaml.safe_load((task_root / TASK_MANIFEST).read_text(encoding="utf-8"))


def observable_interface(task_root: Path) -> dict[str, Any] | None:
    """Render the declared observable interface as plain data.

    `tla_agent_bench.interface.declared_interface` owns the two-shape rule.
    This function only turns the result into the mapping that the staged
    file and the public manifest field carry.
    """

    interface = declared_interface(task_root)
    return None if interface is None else interface.model_dump()


def public_interface(task_root: Path) -> dict[str, Any]:
    """Return only the fields an offline agent may observe.

    A task that declares its interface in a committed `interface.yaml` reaches
    the agent through the same `observable` field as a task that declares it in
    the manifest. The task ID, the title, and the source record stay out.
    """

    manifest = read_manifest(task_root)
    payload = {
        name: manifest[name] for name in PUBLIC_INTERFACE_FIELDS if name in manifest
    }
    interface = observable_interface(task_root)
    if interface is None:
        raise ValueError(f"task declares no observable interface: {task_root}")
    payload["observable"] = interface
    return payload


def public_interface_yaml(task_root: Path) -> str:
    return yaml.safe_dump(public_interface(task_root), sort_keys=False, width=100)


def prompt_text(task_root: Path) -> str:
    """Read one validated public prompt.

    The intake validator rejects source links and source-record sections. This
    call repeats the package validation at the last public boundary. A stale or
    edited prompt must fail before the runner copies it to an agent workspace.
    """

    prompt = task_root / TASK_PROMPT
    text = prompt.read_text(encoding="utf-8")
    if read_manifest(task_root).get("split") == "private":
        lines = text.splitlines()
        if lines and lines[0].startswith("# "):
            lines = lines[1:]
            while lines and not lines[0].strip():
                lines.pop(0)
        text = "\n".join(lines).rstrip() + "\n"
    validate_public_prompt_privacy(prompt)
    return text


def stage_public_task(task_root: Path, workspace: Path, tool_jar: Path) -> None:
    """Copy the public task and the shared tool interface into a workspace."""

    task_destination = workspace / "task"
    task_destination.mkdir(parents=True)
    (task_destination / "interface.yaml").write_text(
        public_interface_yaml(task_root), encoding="utf-8"
    )
    (task_destination / "prompt.md").write_text(
        prompt_text(task_root), encoding="utf-8"
    )
    for source, destination in (
        (task_root / TASK_CONFIGURATIONS, task_destination / "configurations"),
        (task_root / TASK_FILES, task_destination / "files"),
    ):
        if source.is_dir():
            shutil.copytree(source, destination)
    stage_agent_workspace(workspace, tool_jar)
