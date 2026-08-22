"""Strict records for one prompt-to-reference audit."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator

from tla_agent_bench.io import resolve_inside, sha256_file
from tla_agent_bench.models import StrictModel, TaskSpec
from tla_agent_bench.tla.modules import stage1_input_digests


_DIGEST_PATTERN = r"^[0-9a-f]{64}$"
TASK_DEFINITION_REVIEW = Path("analysis/task-definition.yaml")


class TaskDefinitionInputs(StrictModel):
    """Exact prompt and reference that one audit used."""

    source_record_sha256: str = Field(pattern=_DIGEST_PATTERN)
    prompt_sha256: str = Field(pattern=_DIGEST_PATTERN)


class TaskDefinitionReview(StrictModel):
    """A current prompt-to-reference audit."""

    schema_version: Literal["1.0"] = "1.0"
    kind: Literal["task_definition_review"] = "task_definition_review"
    task_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    verdict: Literal["satisfied", "not_satisfied"]
    reason: Literal[
        "prompt_matches_reference",
        "prompt_reference_mismatch",
        "prompt_not_self_contained",
    ]
    explanation: str = Field(min_length=1)
    inputs: TaskDefinitionInputs

    @field_validator("explanation")
    @classmethod
    def explanation_is_not_blank(cls, value: str) -> str:
        """Reject an explanation that contains only white space."""

        if not value.strip():
            raise ValueError("explanation must contain text")
        return value

    @model_validator(mode="after")
    def verdict_matches_reason(self) -> "TaskDefinitionReview":
        """Require the matching reason for a positive audit."""

        matches = self.reason == "prompt_matches_reference"
        if matches != (self.verdict == "satisfied"):
            raise ValueError("the audit verdict and reason do not match")
        return self


def task_definition_inputs(
    package: Path,
    task: TaskSpec,
) -> TaskDefinitionInputs:
    """Digest the current prompt and pinned source record."""

    source_record_sha256 = stage1_input_digests(task, package)[
        "source_record_sha256"
    ]
    assert source_record_sha256 is not None
    return TaskDefinitionInputs(
        source_record_sha256=source_record_sha256,
        prompt_sha256=sha256_file(
            resolve_inside(package, task.prompt_path, label="task prompt")
        ),
    )


def task_definition_review_is_current(
    record: TaskDefinitionReview,
    package: Path,
    task: TaskSpec,
) -> bool:
    """Return whether a review binds the current task-definition inputs."""

    return bool(
        record.task_id == task.task_id
        and record.inputs == task_definition_inputs(package, task)
    )
