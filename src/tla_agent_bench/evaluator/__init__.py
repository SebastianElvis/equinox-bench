"""Private part of the evaluation system.

These modules run only after the evaluation system saves the candidate. They
score the candidate against the source module in the task package.

This file is the only interface that the rest of ``tla_agent_bench`` may import.
``tests/test_package_boundaries.py`` enforces that rule.
"""

from .contracts import lint_task_contract
from .sandbox import (
    SandboxFailure,
    resolve_evaluator_image,
    resolve_control_image,
    total_evaluator_timeout_seconds,
    redact_result,
    score_in_docker,
)
from .schema import PAPER_LABELS, Check
from .scoring import score_task
from .validation import (
    MAX_SUBMISSION_BYTES,
    MAX_SUBMISSION_FILES,
    ValidationFailure,
    validate_submission,
    validate_task_package,
)

__all__ = [
    "Check",
    "PAPER_LABELS",
    "MAX_SUBMISSION_BYTES",
    "MAX_SUBMISSION_FILES",
    "SandboxFailure",
    "ValidationFailure",
    "resolve_evaluator_image",
    "resolve_control_image",
    "total_evaluator_timeout_seconds",
    "lint_task_contract",
    "redact_result",
    "score_in_docker",
    "score_task",
    "validate_submission",
    "validate_task_package",
]
