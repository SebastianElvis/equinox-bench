"""Resolve the declared observable interface of one task package."""

from __future__ import annotations

from pathlib import Path

from .io import load_model
from .models import DeclaredInterface, InterfaceRecord
from .task_package import TASK_INTERFACE


def signature(name: str, parameters: list[str]) -> str:
    """Render one interface name with its parameter names."""

    return f"{name}({', '.join(parameters)})" if parameters else name


def declared_interface(task_root: Path) -> DeclaredInterface | None:
    """Return the declared observable interface, or None when a task has none.

    The interface file is the only interface record.
    """

    committed = task_root / TASK_INTERFACE
    if committed.is_file():
        return load_model(committed, InterfaceRecord)
    return None
