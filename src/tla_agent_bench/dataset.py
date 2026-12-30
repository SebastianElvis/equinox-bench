from __future__ import annotations

import re
from enum import StrEnum
from pathlib import Path
from typing import Literal, Mapping

import yaml
from pydantic import Field, field_validator, model_validator

from .io import load_model, resolve_inside, sha256_file
from .models import (
    DatasetPropertyState,
    StrictModel,
    TaskSpec,
    safe_relative_path,
)
from .task_package import TASK_MANIFEST


class PropertyName(StrEnum):
    SOURCE_RECORD = "source_record"
    BOUNDED_EXECUTION = "bounded_execution"
    BOUNDED_BEHAVIOR_COMPARISON = "bounded_behavior_comparison"
    TASK_DEFINITION = "task_definition"


class FileRecord(StrictModel):
    path: str
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    _validate_path = field_validator("path")(safe_relative_path)


class PropertyObservation(StrictModel):
    state: DatasetPropertyState
    reason: str = Field(min_length=1)
    records: list[FileRecord] = Field(default_factory=list)


class TaskPropertyRecord(StrictModel):
    manifest_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    properties: dict[PropertyName, DatasetPropertyState]

    @model_validator(mode="after")
    def require_all_properties(self) -> "TaskPropertyRecord":
        if set(self.properties) != set(PropertyName):
            raise ValueError("task record must contain every defined property")
        return self


class DatasetMetadata(StrictModel):
    schema_version: Literal["2.0"] = "2.0"
    tasks: dict[str, TaskPropertyRecord]

    @model_validator(mode="after")
    def validate_metadata(self) -> "DatasetMetadata":
        task_ids = list(self.tasks)
        if task_ids != sorted(task_ids):
            raise ValueError("task records must use deterministic task ID order")
        if any(
            re.fullmatch(r"[a-z0-9][a-z0-9-]*", task_id) is None
            for task_id in task_ids
        ):
            raise ValueError("task records contain an invalid task ID")
        return self


def task_manifest_path(task_id: str) -> Path:
    """Return the canonical manifest path for one task ID."""

    return Path("dataset/tasks") / task_id / TASK_MANIFEST


def is_duplicate_lineage(task: TaskSpec, tasks_root: Path) -> bool:
    """Check an explicit curator decision before excluding a package."""
    target = task.duplicate_lineage
    if target is None:
        return False
    manifest = resolve_inside(
        tasks_root, f"{target}/{TASK_MANIFEST.as_posix()}", label="duplicate_lineage"
    )
    if target == task.task_id or not manifest.is_file():
        raise ValueError(f"{task.task_id}: invalid duplicate_lineage target {target}")
    representative = load_model(manifest, TaskSpec)
    if representative.task_id != target or representative.duplicate_lineage is not None:
        raise ValueError(f"{task.task_id}: {target} must represent its lineage")
    source = task.source_record
    other = representative.source_record
    if (
        source.repository != other.repository
        or source.commit != other.commit
        or source.root != other.root
    ):
        raise ValueError(f"{task.task_id}: {target} has a different source")
    return True


def task_matches_properties(
    task: TaskPropertyRecord,
    requirements: Mapping[PropertyName, DatasetPropertyState],
) -> bool:
    return all(
        task.properties[name] is state
        for name, state in requirements.items()
    )


def select_task_records(
    root: Path,
    metadata_path: Path,
    requirements: Mapping[PropertyName, DatasetPropertyState] | None = None,
) -> tuple[DatasetMetadata, list[tuple[str, TaskPropertyRecord]]]:
    root = root.resolve()
    metadata_path = metadata_path.resolve()
    metadata = load_model(metadata_path, DatasetMetadata)
    requirements = requirements or {}
    tasks: list[tuple[str, TaskPropertyRecord]] = []
    for task_id, task in metadata.tasks.items():
        if not task_matches_properties(task, requirements):
            continue
        manifest = root / task_manifest_path(task_id)
        if not manifest.is_file() or sha256_file(manifest) != task.manifest_sha256:
            raise ValueError(
                f"{task_id}: task manifest differs from dataset metadata"
            )
        tasks.append((task_id, task))
    return metadata, tasks
