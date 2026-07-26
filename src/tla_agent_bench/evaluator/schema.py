"""Schema for the private evaluator data.

These models describe `dataset/tasks/<task_id>/evaluator/`. Only the evaluator
reads that data, and only the curator writes it, so the schema lives beside the
evaluator rather than in the public task schema.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import Field, field_validator, model_validator

from ..models import Digest, Identifier, StrictModel, safe_relative_path


class Gate(StrEnum):
    PACKAGE_BUILD = "package_build"
    EXECUTION = "execution"
    NON_VACUITY = "non_vacuity"
    POSITIVE_INCLUSION = "positive_inclusion"
    NEGATIVE_EXCLUSION = "negative_exclusion"
    UNDER_SPECIFICATION = "under_specification"
    OVER_SPECIFICATION = "over_specification"
    SAFETY = "safety"
    LIVENESS = "liveness"
    ROBUSTNESS = "robustness"


class ExpectedOutcome(StrEnum):
    SUCCESS = "success"
    INVARIANT_VIOLATION = "invariant_violation"
    TEMPORAL_VIOLATION = "temporal_violation"
    DEADLOCK = "deadlock"
    FAILURE = "failure"


class CheckSpec(StrictModel):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    gate: Gate
    module: str
    config: str | None = None
    expected: ExpectedOutcome = ExpectedOutcome.SUCCESS
    strategy: str = Field(default="exhaustive", pattern=r"^(exhaustive|simulate)$")
    seed: int | None = None
    simulation_traces: int | None = Field(default=None, ge=1)
    simulation_depth: int | None = Field(default=None, ge=1)
    timeout_seconds: int = Field(ge=1, le=3600)
    required_output: list[str] = Field(default_factory=list)
    forbidden_output: list[str] = Field(default_factory=list)
    max_states: int | None = Field(default=None, ge=1)
    check_deadlocks: bool = True
    description: str = Field(min_length=1)

    _validate_module = field_validator("module")(safe_relative_path)
    _validate_config = field_validator("config")(
        lambda value: safe_relative_path(value) if value else value
    )

    @model_validator(mode="after")
    def validate_simulation(self) -> "CheckSpec":
        if self.strategy == "simulate":
            if self.seed is None or self.simulation_traces is None or self.simulation_depth is None:
                raise ValueError("simulation checks require seed, simulation_traces, and simulation_depth")
        elif any(
            value is not None
            for value in (self.seed, self.simulation_traces, self.simulation_depth)
        ):
            raise ValueError("simulation parameters are only valid with strategy=simulate")
        return self


class PrivateTaskSpec(StrictModel):
    schema_version: str = "1.0"
    task_id: str
    golden_digest: Digest | None = None
    checks: list[CheckSpec] = Field(min_length=1)
    expected_action_coverage: list[Identifier] = Field(default_factory=list)
    minimum_mutants: int = Field(ge=0)
    positive_trace_count: int = Field(ge=0)
    negative_trace_count: int = Field(ge=0)
    fairness_lasso_count: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def unique_checks(self) -> "PrivateTaskSpec":
        ids = [x.id for x in self.checks]
        if len(ids) != len(set(ids)):
            raise ValueError("check IDs must be unique")
        return self


class GateResult(StrictModel):
    gate: Gate
    passed: bool
    checks_run: int
    summary: str
    diagnostics: dict[str, Any] = Field(default_factory=dict)


class TaskResult(StrictModel):
    schema_version: str = "1.0"
    task_id: str
    task_digest: Digest
    submission_digest: Digest
    passed: bool
    gates: list[GateResult]
    metrics: dict[str, float | int | bool | None] = Field(default_factory=dict)
    evaluator_version: str


class FairnessLassoCase(StrictModel):
    case_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    description: str = Field(min_length=1)
    fairness_variant: str = Field(min_length=1)
    expected_liveness: bool
    check_id: str = Field(min_length=1)


class FairnessLassoCorpus(StrictModel):
    schema_version: str = "1.0"
    task_id: str
    cases: list[FairnessLassoCase]
