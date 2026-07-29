"""Schema for the private evaluator result.

The scoring reference is the pinned upstream module in the task package, so no
private per-task check data exists. Only the evaluator writes these records.
They stay beside the evaluator, because the public task schema must not
describe an evaluator verdict.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import Field

from ..models import Digest, StrictModel


class Gate(StrEnum):
    """The five mandatory gates, in strictness order."""

    PACKAGE_BUILD = "package_build"
    EXECUTION = "execution"
    NON_VACUITY = "non_vacuity"
    UNDER_SPECIFICATION = "under_specification"
    OVER_SPECIFICATION = "over_specification"


#: How one gate ended. `fail` names a protocol failure that belongs to the
#: candidate. `infrastructure_error` names a gate the evaluator could not
#: complete. The two must stay distinct, because an infrastructure failure is
#: not a protocol failure.
GateVerdict = Literal["pass", "fail", "infrastructure_error"]


class GateResult(StrictModel):
    gate: Gate
    passed: bool
    verdict: GateVerdict
    checks_run: int
    summary: str
    diagnostics: dict[str, Any] = Field(default_factory=dict)


class TaskResult(StrictModel):
    schema_version: str = "2.0"
    task_id: str
    task_digest: Digest
    submission_digest: Digest
    passed: bool
    #: The gates the evaluator could not complete, or nothing. A result that
    #: names one leaves the denominator. It does not count against the
    #: candidate.
    infrastructure_error: str | None = None
    gates: list[GateResult]
    metrics: dict[str, float | int | bool | None] = Field(default_factory=dict)
    evaluator_version: str
