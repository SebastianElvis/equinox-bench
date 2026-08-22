"""Strict records for one prompt-to-source audit."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator

from tla_agent_bench.io import resolve_inside, sha256_file
from tla_agent_bench.models import StrictModel, TaskSpec, safe_relative_path
from tla_agent_bench.task_package import (
    BEHAVIOR_CONFIG,
    SOURCE_ADAPTER,
    TASK_INTERFACE,
)
from tla_agent_bench.tla.modules import stage1_input_digests


_DIGEST_PATTERN = r"^[0-9a-f]{64}$"
TASK_DEFINITION_REVIEW = Path("analysis/task-definition.yaml")


class TaskDefinitionSourceDocument(StrictModel):
    """One source document that the review used."""

    path: str
    sha256: str = Field(pattern=_DIGEST_PATTERN)

    _validate_path = field_validator("path")(safe_relative_path)


class TaskDefinitionInputs(StrictModel):
    """Exact package inputs that one task-definition review used."""

    source_record_sha256: str = Field(pattern=_DIGEST_PATTERN)
    prompt_sha256: str = Field(pattern=_DIGEST_PATTERN)
    interface_sha256: str = Field(pattern=_DIGEST_PATTERN)
    source_adapter_sha256: str = Field(pattern=_DIGEST_PATTERN)
    behavior_config_sha256: str = Field(pattern=_DIGEST_PATTERN)
    source_documents: list[TaskDefinitionSourceDocument] = Field(min_length=1)

    @model_validator(mode="after")
    def source_document_paths_are_unique(self) -> "TaskDefinitionInputs":
        """Reject two records for one source document path."""

        paths = [document.path for document in self.source_documents]
        if len(paths) != len(set(paths)):
            raise ValueError("source document paths must be unique")
        return self


class TaskDefinitionMapping(StrictModel):
    """Exact prompt and source text that one audit mapping uses."""

    prompt: str = Field(min_length=1)
    source_document: str
    source: str = Field(min_length=1)

    _validate_source_document = field_validator("source_document")(
        safe_relative_path
    )


class TaskDefinitionReview(StrictModel):
    """A current audit of a public task definition."""

    schema_version: Literal["1.0"] = "1.0"
    kind: Literal["task_definition_review"] = "task_definition_review"
    task_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    verdict: Literal["satisfied", "not_satisfied"]
    reason: Literal[
        "prompt_matches_source",
        "prompt_not_self_contained",
        "prompt_source_mismatch",
        "missing_protocol_docs",
        "private_source_material",
    ]
    explanation: str = Field(min_length=1)
    mappings: list[TaskDefinitionMapping]
    inputs: TaskDefinitionInputs

    @field_validator("explanation")
    @classmethod
    def explanation_is_not_blank(cls, value: str) -> str:
        """Reject an explanation that contains only white space."""

        if not value.strip():
            raise ValueError("explanation must contain text")
        return value

    @model_validator(mode="after")
    def verdict_matches_record(self) -> "TaskDefinitionReview":
        """Require mappings and the matching reason for a positive audit."""

        if self.verdict == "satisfied" and not self.mappings:
            raise ValueError("a satisfied review must contain source mappings")
        if self.verdict == "satisfied" and self.reason != "prompt_matches_source":
            raise ValueError("a satisfied review must use prompt_matches_source")
        if self.verdict == "not_satisfied" and self.reason == "prompt_matches_source":
            raise ValueError("a negative review cannot use prompt_matches_source")
        return self


def task_definition_inputs(
    package: Path,
    task: TaskSpec,
) -> TaskDefinitionInputs:
    """Digest each current input to a task-definition review."""

    documents_by_source_path = {
        item.source_path: item.local_path
        for item in task.local_files
        if item.source_id == "primary"
    }
    source_documents = []
    for source_path in task.source_record.documents:
        local_path = documents_by_source_path.get(source_path)
        if local_path is None:
            raise ValueError(
                f"source document has no imported file: {source_path}"
            )
        document = resolve_inside(
            package,
            local_path,
            label="source document",
        )
        source_documents.append(
            TaskDefinitionSourceDocument(
                path=local_path,
                sha256=sha256_file(document),
            )
        )

    source_record_sha256 = stage1_input_digests(task, package)[
        "source_record_sha256"
    ]
    assert source_record_sha256 is not None
    return TaskDefinitionInputs(
        source_record_sha256=source_record_sha256,
        prompt_sha256=sha256_file(
            resolve_inside(package, task.prompt_path, label="task prompt")
        ),
        interface_sha256=sha256_file(
            resolve_inside(
                package,
                TASK_INTERFACE.as_posix(),
                label="task interface",
            )
        ),
        source_adapter_sha256=sha256_file(
            resolve_inside(
                package,
                SOURCE_ADAPTER.as_posix(),
                label="source adapter",
            )
        ),
        behavior_config_sha256=sha256_file(
            resolve_inside(
                package,
                BEHAVIOR_CONFIG.as_posix(),
                label="behavior configuration",
            )
        ),
        source_documents=sorted(
            source_documents,
            key=lambda document: document.path,
        ),
    )


def task_definition_review_is_current(
    record: TaskDefinitionReview,
    package: Path,
    task: TaskSpec,
) -> bool:
    """Return whether a review binds the current task-definition inputs."""

    if record.task_id != task.task_id:
        return False
    if record.inputs != task_definition_inputs(package, task):
        return False
    prompt = resolve_inside(package, task.prompt_path, label="task prompt").read_text(
        encoding="utf-8"
    )
    mapped_documents = {mapping.source_document for mapping in record.mappings}
    documents = {
        item.path: resolve_inside(package, item.path, label="source document").read_text(
            encoding="utf-8"
        )
        for item in record.inputs.source_documents
        if item.path in mapped_documents
    }
    return all(
        mapping.prompt in prompt
        and mapping.source_document in documents
        and mapping.source in documents[mapping.source_document]
        for mapping in record.mappings
    )
