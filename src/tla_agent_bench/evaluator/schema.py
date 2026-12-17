"""Schema for the private evaluator result.

The source module in the task package is the scoring reference. Thus, the task
package contains no private check data. Only the evaluator writes these
records. The public task schema does not describe an evaluator verdict.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import Field

from ..models import Digest, StrictModel


class Check(StrEnum):
    """The five mandatory checks, in evaluation order.

    The paper names these checks G1 to G5. `Check.label` returns that name.
    The enum value stays as it is, because every saved record holds it.

    ==========  ==================  =========================================
    Paper       Value               Meaning
    ==========  ==================  =========================================
    G1          package_build       The package and the interface build.
    G2          execution           TLC executes the output.
    G3          multiple_state      The output reaches more than one state.
    G4          required_behavior   The output admits every source behavior.
    G5          extra_behavior      The output admits no other behavior.
    ==========  ==================  =========================================
    """

    PACKAGE_BUILD = "package_build"
    EXECUTION = "execution"
    MULTIPLE_STATE = "multiple_state"
    REQUIRED_BEHAVIOR = "required_behavior"
    EXTRA_BEHAVIOR = "extra_behavior"

    @property
    def label(self) -> str:
        """Return the paper name of this check, from G1 to G5."""

        return PAPER_LABELS[self]


#: The paper name of each check. `paper/sections/design.tex` defines them.
PAPER_LABELS: dict[Check, str] = {
    Check.PACKAGE_BUILD: "G1",
    Check.EXECUTION: "G2",
    Check.MULTIPLE_STATE: "G3",
    Check.REQUIRED_BEHAVIOR: "G4",
    Check.EXTRA_BEHAVIOR: "G5",
}

#: How one check ended. `fail` names a protocol difference or a fault that belongs
#: to the candidate. `resource_limit` names an incomplete behavior comparison that
#: used its declared resource budget. Both verdicts fail the gate.
#: `infrastructure_error` names a broken evaluator operation. It stays
#: distinct because an infrastructure failure is not a candidate failure.
CheckVerdict = Literal["pass", "fail", "resource_limit", "infrastructure_error"]


class CheckResult(StrictModel):
    check: Check
    passed: bool
    verdict: CheckVerdict
    checks_run: int
    summary: str
    diagnostics: dict[str, Any] = Field(default_factory=dict)


class TaskResult(StrictModel):
    schema_version: str = "4.0"
    task_id: str
    task_digest: Digest
    submission_digest: Digest
    passed: bool
    #: The checks that the evaluator could not complete, or nothing. The report
    #: excludes such a result from the denominator.
    infrastructure_error: str | None = None
    checks: list[CheckResult]
    metrics: dict[str, float | int | bool | None] = Field(default_factory=dict)
    evaluator_version: str
