from __future__ import annotations

from enum import StrEnum
from pathlib import PurePosixPath
from typing import Annotated, Any, Literal

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


Identifier = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_]*$")]
# TLA+ accepts module names with a numeric prefix when the name is not purely
# numeric (for example, the pinned upstream module ``2PCwithBTM``). Keep this
# grammar separate from operator and constant identifiers.
ModuleIdentifier = Annotated[
    str,
    Field(
        pattern=(
            r"^(?:[A-Za-z][A-Za-z0-9_]*|[0-9]+[A-Za-z_][A-Za-z0-9_]*)$"
        )
    ),
]
# PlusCal-generated TLA+ state names may start with digits when the remaining
# name is nonnumeric (for example, ``2avSent`` in the pinned Byzantine Paxos
# source).  Keep this wider grammar limited to state-variable fields.
StateIdentifier = Annotated[
    str,
    Field(
        pattern=(
            r"^(?:[A-Za-z][A-Za-z0-9_]*|[0-9]+[A-Za-z_][A-Za-z0-9_]*)$"
        )
    ),
]
Digest = Annotated[str, Field(pattern=r"^sha256:[0-9a-f]{64}$")]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Domain(StrEnum):
    DISTRIBUTED = "distributed"
    CONCURRENT = "concurrent"


class Difficulty(StrEnum):
    ANCHOR = "anchor"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"


class Split(StrEnum):
    DEV = "dev"
    PRIVATE = "private"


class SubmissionMode(StrEnum):
    TLA = "tla"
    PLUSCAL = "pluscal"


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


class ArtifactDerivationKind(StrEnum):
    VERBATIM = "verbatim"
    MECHANICAL_TRANSFORM = "mechanical_transform"


class Readiness(StrEnum):
    BLOCKED = "blocked"
    READY = "ready"


def _safe_relative_path(value: str) -> str:
    path = PurePosixPath(value)
    if "\\" in value or path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError("path must be non-empty, relative, and may not contain '..'")
    return value


class ObservableVariable(StrictModel):
    name: StateIdentifier
    tla_type: str = Field(min_length=1)
    description: str = Field(min_length=1)


class RequiredAction(StrictModel):
    name: Identifier
    parameters: list[Identifier] = Field(default_factory=list)
    description: str = Field(min_length=1)


class ObservableInterface(StrictModel):
    type_definitions: dict[Identifier, str] = Field(default_factory=dict)
    variables: list[ObservableVariable]
    # An intake-stage task (see EARLY_CURATOR_STATUSES) may not have a
    # curated action list yet. Full curation must still add one before the
    # task reaches "draft".
    actions: list[RequiredAction] = Field(default_factory=list)
    required_operators: list[Identifier] = Field(
        default_factory=lambda: ["Init", "Next", "Spec", "TypeOK", "Safety"]
    )

    @model_validator(mode="after")
    def unique_names(self) -> "ObservableInterface":
        for label, values in (
            ("variable", [x.name for x in self.variables]),
            ("action", [x.name for x in self.actions]),
            ("operator", self.required_operators),
        ):
            if len(values) != len(set(values)):
                raise ValueError(f"duplicate {label} name")
        if any(not value.strip() for value in self.type_definitions.values()):
            raise ValueError("observable type definitions may not be empty")
        return self


class ModelConfiguration(StrictModel):
    id: Identifier
    config: str
    kind: str = Field(pattern=r"^(small|medium|edge|liveness)$")
    timeout_seconds: int = Field(ge=1, le=3600)
    max_states: int | None = Field(default=None, ge=1)

    _validate_config = field_validator("config")(_safe_relative_path)


class Provenance(StrictModel):
    source_id: str = Field(min_length=1)
    lineage: str = Field(min_length=1)
    license: str = Field(min_length=1)
    oracle_kind: Literal["artifact"]


class ArtifactFile(StrictModel):
    path: str
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    _validate_path = field_validator("path")(_safe_relative_path)


class MechanicalTransform(StrictModel):
    name: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")
    description: str = Field(min_length=1)
    tool_version: str = Field(min_length=1)
    deterministic: bool

    @field_validator("description", "tool_version")
    @classmethod
    def non_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("value may not be blank")
        return value


class ArtifactReadiness(StrictModel):
    breadth: Readiness
    release: Readiness
    notes: str = ""

    @model_validator(mode="after")
    def release_requires_breadth(self) -> "ArtifactReadiness":
        if self.release == Readiness.READY and self.breadth != Readiness.READY:
            raise ValueError("release readiness requires breadth readiness")
        return self


class ArtifactProvenance(StrictModel):
    """Immutable upstream identity and local byte-level provenance for one task."""

    schema_version: str = Field(default="1.0", pattern=r"^1\.0$")
    task_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    repository: AnyHttpUrl
    commit: str = Field(pattern=r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
    license: str = Field(min_length=1)
    license_verified: bool
    root_module: ArtifactFile
    dependencies: list[ArtifactFile] = Field(default_factory=list)
    derivation: ArtifactDerivationKind
    transform: MechanicalTransform | None = None
    readiness: ArtifactReadiness

    @field_validator("repository")
    @classmethod
    def repository_is_http(cls, value: AnyHttpUrl) -> AnyHttpUrl:
        if value.scheme not in {"http", "https"}:
            raise ValueError("repository must use HTTP or HTTPS")
        return value

    @field_validator("license")
    @classmethod
    def license_is_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("license may not be blank")
        return value

    @model_validator(mode="after")
    def validate_derivation_and_files(self) -> "ArtifactProvenance":
        if not self.root_module.path.endswith(".tla"):
            raise ValueError("root_module.path must name a .tla file")
        paths = [self.root_module.path, *(item.path for item in self.dependencies)]
        if len(paths) != len(set(paths)):
            raise ValueError("root module and dependency paths must be unique")
        if self.derivation == ArtifactDerivationKind.VERBATIM and self.transform is not None:
            raise ValueError("verbatim artifacts may not declare a transform")
        if (
            self.derivation == ArtifactDerivationKind.MECHANICAL_TRANSFORM
            and self.transform is None
        ):
            raise ValueError("mechanical_transform artifacts require a transform declaration")
        if self.transform is not None and not self.transform.deterministic:
            raise ValueError("mechanical transforms must be deterministic")
        if self.readiness.release == Readiness.READY and not self.license_verified:
            raise ValueError("release-ready artifacts require a verified license")
        return self


# A task moves through one maturity ladder. The early statuses cover the
# intake pass: pin a source, import it, smoke-test it, write a prompt. A
# task only needs full public/private curation (three configurations,
# mutants, hidden traces) once it reaches "draft" or later.
EARLY_CURATOR_STATUSES = frozenset(
    {"inventoried", "imported", "smoke_validated", "prompt_ready"}
)
CURATOR_STATUSES = EARLY_CURATOR_STATUSES | frozenset(
    {"planned", "draft", "audited", "released"}
)


class TaskSpec(StrictModel):
    schema_version: str = "1.0"
    task_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    prompt_version: str = Field(min_length=1)
    split: Split
    domain: Domain
    category: str = Field(min_length=1)
    difficulty: Difficulty
    provenance: Provenance
    constants: dict[str, Any] = Field(default_factory=dict)
    observable: ObservableInterface
    configurations: list[ModelConfiguration] = Field(min_length=1)
    allowed_modules: list[str] = Field(default_factory=list)
    has_liveness: bool = False
    has_fault_model: bool = False
    multiphase: bool = False
    curator_status: str = Field(
        pattern=r"^(inventoried|imported|smoke_validated|prompt_ready|planned|draft|audited|released)$"
    )

    @model_validator(mode="after")
    def validate_configs_and_liveness(self) -> "TaskSpec":
        ids = [x.id for x in self.configurations]
        if len(ids) != len(set(ids)):
            raise ValueError("configuration IDs must be unique")
        if self.curator_status not in EARLY_CURATOR_STATUSES:
            kinds = {x.kind for x in self.configurations}
            if not {"small", "medium", "edge"}.issubset(kinds):
                raise ValueError(
                    "small, medium, and edge configurations are required "
                    "once a task leaves the early intake statuses"
                )
        required = set(self.observable.required_operators)
        if self.has_liveness and "Liveness" not in required:
            raise ValueError("liveness tasks must require a Liveness operator")
        return self


class SubmissionManifest(StrictModel):
    schema_version: str = "1.0"
    entry_module: Identifier = "Solution"
    mode: SubmissionMode
    configurations: list[str] = Field(default_factory=lambda: ["Solution.cfg"])
    auxiliary_files: list[str] = Field(default_factory=list)

    @field_validator("configurations", "auxiliary_files")
    @classmethod
    def safe_paths(cls, values: list[str]) -> list[str]:
        return [_safe_relative_path(value) for value in values]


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

    _validate_module = field_validator("module")(_safe_relative_path)
    _validate_config = field_validator("config")(
        lambda value: _safe_relative_path(value) if value else value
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
    oracle_digest: Digest | None = None
    checks: list[CheckSpec] = Field(min_length=1)
    expected_action_coverage: list[Identifier] = Field(default_factory=list)
    minimum_mutants: int = Field(default=12, ge=0)
    positive_trace_count: int = Field(default=20, ge=0)
    negative_trace_count: int = Field(default=20, ge=0)
    fairness_lasso_count: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def unique_checks(self) -> "PrivateTaskSpec":
        ids = [x.id for x in self.checks]
        if len(ids) != len(set(ids)):
            raise ValueError("check IDs must be unique")
        return self


class ProcessResult(StrictModel):
    command: list[str]
    exit_code: int | None
    timed_out: bool = False
    duration_seconds: float
    stdout: str = ""
    stderr: str = ""
    states_found: int | None = None
    distinct_states: int | None = None
    action_counts: dict[str, int] = Field(default_factory=dict)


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


class SourceRecord(StrictModel):
    source_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    title: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    url: str | None = None
    revision: str | None = None
    venue: str | None = None
    year: int | None = Field(default=None, ge=1900, le=2100)
    doi: str | None = None
    license: str = Field(min_length=1)
    license_verified: bool
    public_tla_exposure: str = Field(pattern=r"^(none|partial|full)$")
    notes: str = ""


class SourceRegistry(StrictModel):
    schema_version: str = "1.0"
    sources: list[SourceRecord]

    @model_validator(mode="after")
    def unique_sources(self) -> "SourceRegistry":
        ids = [source.source_id for source in self.sources]
        if len(ids) != len(set(ids)):
            raise ValueError("source IDs must be unique")
        return self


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
