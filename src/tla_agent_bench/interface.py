"""Resolve the declared observable interface of one task package.

A task declares this interface in one of two shapes. An older task holds an
`observable` block in its manifest. A newer task holds a committed
`task-input/interface.yaml`. Both shapes name the same thing: the public names
that a candidate module must provide.

This module states the resolution rule once. The public task reader and the
private evaluator both read the interface from here, so no side can become inconsistent.

The resolver reports declared names only. It never invents a TLA+ type or a
description for a name that the package does not declare.
"""

from __future__ import annotations

from pathlib import Path

from .io import load_model
from .models import DeclaredInterface, InterfaceRecord, TaskSpec
from .task_package import TASK_INTERFACE, TASK_MANIFEST


def signature(name: str, parameters: list[str]) -> str:
    """Render one interface name with its declared parameter names."""

    return f"{name}({', '.join(parameters)})" if parameters else name


def declared_interface(task_root: Path) -> DeclaredInterface | None:
    """Return the declared observable interface, or None when a task has none.

    A committed `task-input/interface.yaml` wins, because a curator writes it
    after the manifest block. The manifest block supplies the same names for a
    task that commits no interface file. The manifest block declares no
    constants, so a task in that shape reports an empty constant list.
    """

    committed = task_root / TASK_INTERFACE
    if committed.is_file():
        return load_model(committed, InterfaceRecord).interface
    task = load_model(task_root / TASK_MANIFEST, TaskSpec)
    if task.observable is None:
        return None
    return DeclaredInterface(
        variables=[item.name for item in task.observable.variables],
        actions=[
            signature(item.name, item.parameters) for item in task.observable.actions
        ],
        operators=list(task.observable.required_operators),
    )
