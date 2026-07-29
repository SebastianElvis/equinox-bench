"""Schema for the private evaluator result.

The source module in the task package is the scoring reference. Thus, the task
package contains no private check data. Only the evaluator writes these
records. The public task schema does not describe an evaluator verdict.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import AliasChoices, Field

from ..models import Digest, StrictModel


class Check(StrEnum):
    """The five mandatory checks, in evaluation order."""

    PACKAGE_BUILD = "package_build"
    EXECUTION = "execution"
    MULTIPLE_STATE = "multiple_state"
    REQUIRED_BEHAVIOR = "required_behavior"
    EXTRA_BEHAVIOR = "extra_behavior"

    @classmethod
    def _missing_(cls, value: object) -> Check | None:
        legacy_names = {
            "non_vacuity": cls.MULTIPLE_STATE,
            "under_specification": cls.REQUIRED_BEHAVIOR,
            "over_specification": cls.EXTRA_BEHAVIOR,
        }
        return legacy_names.get(value) if isinstance(value, str) else None


#: How one check ended. `fail` names a protocol failure that belongs to the
#: candidate. `infrastructure_error` names a check the evaluator could not
#: complete. The two must stay distinct, because an infrastructure failure is
#: not a protocol failure.
CheckVerdict = Literal["pass", "fail", "infrastructure_error"]


class CheckResult(StrictModel):
    check: Check = Field(validation_alias=AliasChoices("check", "gate"))
    passed: bool
    verdict: CheckVerdict
    checks_run: int
    summary: str
    diagnostics: dict[str, Any] = Field(default_factory=dict)


class TaskResult(StrictModel):
    schema_version: str = "3.0"
    task_id: str
    task_digest: Digest
    submission_digest: Digest
    passed: bool
    #: The checks that the evaluator could not complete, or nothing. The report
    #: excludes such a result from the denominator.
    infrastructure_error: str | None = None
    checks: list[CheckResult] = Field(
        validation_alias=AliasChoices("checks", "gates")
    )
    metrics: dict[str, float | int | bool | None] = Field(default_factory=dict)
    evaluator_version: str
