"""Private evaluator side of the harness.

These modules run only after the harness freezes the candidate. They score the
candidate against the pinned upstream module in the task package.

This file is the only surface the rest of ``tla_agent_bench`` may import.
``tests/test_package_boundaries.py`` enforces that rule.
"""

from .contracts import lint_task_contract
from .sandbox import (
    SandboxFailure,
    aggregate_timeout_seconds,
    redact_result,
    score_in_docker,
)
from .schema import Gate
from .scoring import score_task
from .validation import ValidationFailure, validate_submission, validate_task_package

__all__ = [
    "Gate",
    "SandboxFailure",
    "ValidationFailure",
    "aggregate_timeout_seconds",
    "lint_task_contract",
    "redact_result",
    "score_in_docker",
    "score_task",
    "validate_submission",
    "validate_task_package",
]
