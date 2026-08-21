"""Define the outcome that the paper derives from the public check record.

The archived campaign record contains an obsolete ``official_pass`` field that
applied a token-accounting rule. The experiment did not use that rule. The
paper therefore derives semantic success from the five public check verdicts.
This module owns that derivation for the macros, tables, and figures.
"""

from __future__ import annotations

from typing import Any


FIVE_CHECKS = (
    "package_build",
    "execution",
    "multiple_state",
    "required_behavior",
    "extra_behavior",
)


def five_check_pass(record: dict[str, Any]) -> bool:
    """Return true when a run passes all five benchmark checks.

    Old checkpoint fixtures can contain only ``official_pass``. Use that field
    only when the record has no check mapping. A complete check mapping always
    takes precedence, so the obsolete accounting field cannot change a paper
    result.
    """

    checks = record.get("checks")
    if not isinstance(checks, dict):
        return record.get("official_pass") is True
    return all(checks.get(check) == "pass" for check in FIVE_CHECKS)


def first_rejection(record: dict[str, Any]) -> str:
    """Return the first public outcome that prevents a five-check pass."""

    if record.get("submission_valid") is not True:
        return "invalid submission"
    if record.get("evaluator_error") is not None:
        return "evaluator error"
    checks = record.get("checks")
    if not isinstance(checks, dict):
        return "pass" if record.get("official_pass") is True else "unknown"
    for check in FIVE_CHECKS:
        if checks.get(check) != "pass":
            return check
    return "pass"
