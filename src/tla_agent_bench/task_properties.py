from __future__ import annotations

import hashlib
from enum import StrEnum
from pathlib import Path
from typing import Literal, Mapping

import yaml
from pydantic import Field, field_validator, model_validator

from .models import (
    Category,
    DatasetProperties,
    DatasetPropertyState,
    Domain,
    Split,
    StrictModel,
    _safe_relative_path,
)


class PropertyName(StrEnum):
    SOURCE_PROVENANCE = "source_provenance"
    BOUNDED_EXECUTION = "bounded_execution"
    TASK_DEFINITION = "task_definition"
    SEMANTIC_VALIDATION = "semantic_validation"
    EVALUATOR_VALIDATION = "evaluator_validation"


class EvidenceReference(StrictModel):
    path: str
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    _validate_path = field_validator("path")(_safe_relative_path)


class PropertyObservation(StrictModel):
    state: DatasetPropertyState
    reason: str = Field(min_length=1)
    evidence: list[EvidenceReference] = Field(default_factory=list)


class TaskPropertyRecord(StrictModel):
    task_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    manifest_path: str
    manifest_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    domain: Domain
    category: Category
    split: Split
    has_liveness: bool
    properties: dict[PropertyName, PropertyObservation]

    _validate_manifest_path = field_validator("manifest_path")(_safe_relative_path)

    @model_validator(mode="after")
    def require_all_properties(self) -> "TaskPropertyRecord":
        if set(self.properties) != set(PropertyName):
            raise ValueError("task record must contain every defined property")
        return self


class PropertyStateCounts(StrictModel):
    satisfied: int = Field(ge=0)
    not_satisfied: int = Field(ge=0)
    unknown: int = Field(ge=0)


class TaskPropertyRegistry(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    registry_version: str = Field(min_length=1)
    property_names: list[PropertyName]
    summary: dict[PropertyName, PropertyStateCounts]
    tasks: list[TaskPropertyRecord]

    @model_validator(mode="after")
    def validate_registry(self) -> "TaskPropertyRegistry":
        if self.property_names != list(PropertyName):
            raise ValueError("property_names must use the canonical order")
        task_ids = [task.task_id for task in self.tasks]
        if task_ids != sorted(task_ids):
            raise ValueError("task records must use deterministic task ID order")
        if len(task_ids) != len(set(task_ids)):
            raise ValueError("task records contain duplicate task IDs")
        for name in PropertyName:
            observed = PropertyStateCounts(
                **{
                    state.value: sum(
                        task.properties[name].state is state for task in self.tasks
                    )
                    for state in DatasetPropertyState
                }
            )
            if self.summary.get(name) != observed:
                raise ValueError(f"summary differs from task records for {name.value}")
        return self


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_yaml_model(path: Path, model_type):
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    return model_type.model_validate(payload)


def task_matches_properties(
    task: TaskPropertyRecord,
    requirements: Mapping[PropertyName, DatasetPropertyState],
) -> bool:
    return all(
        task.properties[name].state is state
        for name, state in requirements.items()
    )


def declared_property_map(
    properties: DatasetProperties,
) -> dict[PropertyName, DatasetPropertyState]:
    return {
        PropertyName(name): state
        for name, state in properties.model_dump(mode="python").items()
    }


def select_task_records(
    root: Path,
    registry_path: Path,
    requirements: Mapping[PropertyName, DatasetPropertyState] | None = None,
) -> tuple[TaskPropertyRegistry, list[TaskPropertyRecord]]:
    root = root.resolve()
    registry_path = registry_path.resolve()
    registry = load_yaml_model(registry_path, TaskPropertyRegistry)
    requirements = requirements or {}
    tasks: list[TaskPropertyRecord] = []
    for task in registry.tasks:
        if not task_matches_properties(task, requirements):
            continue
        manifest = root / task.manifest_path
        if not manifest.is_file() or sha256_file(manifest) != task.manifest_sha256:
            raise ValueError(
                f"{task.task_id}: task manifest differs from the property registry"
            )
        tasks.append(task)
    return registry, tasks
