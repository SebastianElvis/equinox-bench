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
    UNASSIGNED = "unassigned"


class DatasetPropertyState(StrEnum):
    SATISFIED = "satisfied"
    NOT_SATISFIED = "not_satisfied"
    UNKNOWN = "unknown"


class DatasetProperties(StrictModel):
    """Compact facts used to select tasks for a benchmark dataset."""

    source_record: DatasetPropertyState = DatasetPropertyState.UNKNOWN
    bounded_execution: DatasetPropertyState = DatasetPropertyState.UNKNOWN
    task_definition: DatasetPropertyState = DatasetPropertyState.UNKNOWN
    semantic_validation: DatasetPropertyState = DatasetPropertyState.UNKNOWN
    evaluator_validation: DatasetPropertyState = DatasetPropertyState.UNKNOWN


class Category(StrEnum):
    """Closed taxonomy matching the benchmark's predeclared 150-task quotas."""

    CONSENSUS_SMR = "consensus_smr"
    BYZANTINE_AGREEMENT_BROADCAST = "byzantine_agreement_broadcast"
    ELECTION_MEMBERSHIP_CLOCKS_SNAPSHOTS_TERMINATION = (
        "election_membership_clocks_snapshots_termination"
    )
    TRANSACTIONS_STORAGE_REPLICATION_CONSISTENCY = (
        "transactions_storage_replication_consistency"
    )
    RECONFIGURATION_TOPOLOGY_COORDINATION = "reconfiguration_topology_coordination"
    MUTUAL_EXCLUSION_LOCKS = "mutual_exclusion_locks"
    CONCURRENT_DATA_STRUCTURES = "concurrent_data_structures"
    SCHEDULING_WORK_STEALING_BARRIERS = "scheduling_work_stealing_barriers"
    MEMORY_RECLAMATION = "memory_reclamation"
    PERSISTENT_RECOVERABLE_CONCURRENCY = "persistent_recoverable_concurrency"
    WEAK_MEMORY = "weak_memory"
    CONCURRENT_TRANSACTIONS_MISC = "concurrent_transactions_misc"


_CATEGORY_DOMAIN = {
    **{
        category: Domain.DISTRIBUTED
        for category in (
            Category.CONSENSUS_SMR,
            Category.BYZANTINE_AGREEMENT_BROADCAST,
            Category.ELECTION_MEMBERSHIP_CLOCKS_SNAPSHOTS_TERMINATION,
            Category.TRANSACTIONS_STORAGE_REPLICATION_CONSISTENCY,
            Category.RECONFIGURATION_TOPOLOGY_COORDINATION,
        )
    },
    **{
        category: Domain.CONCURRENT
        for category in (
            Category.MUTUAL_EXCLUSION_LOCKS,
            Category.CONCURRENT_DATA_STRUCTURES,
            Category.SCHEDULING_WORK_STEALING_BARRIERS,
            Category.MEMORY_RECLAMATION,
            Category.PERSISTENT_RECOVERABLE_CONCURRENCY,
            Category.WEAK_MEMORY,
            Category.CONCURRENT_TRANSACTIONS_MISC,
        )
    },
}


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


class DeclaredInterface(StrictModel):
    """The names and signatures that a candidate must provide."""

    constants: list[Identifier] = Field(default_factory=list)
    variables: list[StateIdentifier] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)
    operators: list[str] = Field(default_factory=list)

    @field_validator("actions", "operators")
    @classmethod
    def nonempty_signatures(cls, values: list[str]) -> list[str]:
        if any(not value.strip() for value in values):
            raise ValueError("interface signatures may not be empty")
        return values

    @model_validator(mode="after")
    def unique_entries(self) -> "DeclaredInterface":
        for label, values in (
            ("constant", self.constants),
            ("variable", self.variables),
            ("action", self.actions),
            ("operator", self.operators),
        ):
            if len(values) != len(set(values)):
                raise ValueError(f"duplicate interface {label}")
        return self


class InterfaceArtifact(StrictModel):
    """A compact observable interface for an intake-stage task."""

    schema_version: Literal["1.0"] = "1.0"
    task_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    interface: DeclaredInterface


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


# A task moves through one maturity ladder. The early statuses cover stage 1
# and the start of stage 2: pin a source, admit it, write a prompt. One
# command runs all of stage 1, so "admitted" covers the import and the
# bounded execution together. A task only needs full public/private curation
# (three configurations, mutants, hidden traces) once it reaches "draft" or
# later. "eval_ready" (a candidate that passed intake-pilot admission checks)
# sits at the same rung as "planned" (ready to enter full curation) rather
# than as a separate rung, so no additional pattern value is needed for it.
EARLY_CURATOR_STATUSES = frozenset({"inventoried", "admitted", "prompt_ready"})
CURATOR_STATUSES = EARLY_CURATOR_STATUSES | frozenset(
    {"planned", "draft", "audited", "released"}
)

_COMMIT_PATTERN = r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$"
_SHA256_PATTERN = r"^[0-9a-f]{64}$"
_SOURCE_ID_PATTERN = r"^[a-z][a-z0-9-]*$"


class UpstreamFileRole(StrEnum):
    ROOT = "root"
    DEPENDENCY = "dependency"
    CONFIG = "config"
    DOCUMENT = "document"
    LICENSE = "license"
    EXTERNAL_DEPENDENCY = "external_dependency"
    EXTERNAL_LICENSE = "external_license"


class UpstreamLicense(StrictModel):
    identifier: str = Field(min_length=1)
    url: AnyHttpUrl
    upstream_path: str

    _validate_path = field_validator("upstream_path")(_safe_relative_path)


class UpstreamExternalSource(StrictModel):
    """An immutable, separately licensed TLA+ module dependency."""

    source_id: str = Field(pattern=_SOURCE_ID_PATTERN)
    repository: AnyHttpUrl
    commit: str = Field(pattern=_COMMIT_PATTERN)
    modules: list[str] = Field(min_length=1)
    license: UpstreamLicense

    _validate_modules = field_validator("modules")(
        lambda values: [_safe_relative_path(value) for value in values]
    )

    @model_validator(mode="after")
    def validate_external_paths(self) -> "UpstreamExternalSource":
        if self.source_id == "primary":
            raise ValueError("external source_id may not be 'primary'")
        if any(not path.endswith(".tla") for path in self.modules):
            raise ValueError("external modules entries must name .tla files")
        if len(self.modules) != len(set(self.modules)):
            raise ValueError("external modules entries must be unique")
        if self.license.upstream_path in self.modules:
            raise ValueError("external license path must differ from module paths")
        return self


class UpstreamSourceLineRecord(StrictModel):
    """A line range in an immutable upstream document."""

    path: str
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)

    _validate_path = field_validator("path")(_safe_relative_path)

    @model_validator(mode="after")
    def validate_line_range(self) -> "UpstreamSourceLineRecord":
        if self.line_end < self.line_start:
            raise ValueError("line_end must be greater than or equal to line_start")
        return self


class UpstreamTlcOptions(StrictModel):
    """Source-declared TLC options with an auditable upstream record."""

    check_deadlocks: bool = True
    record: UpstreamSourceLineRecord | None = None

    @model_validator(mode="after")
    def require_record_for_disabled_check(self) -> "UpstreamTlcOptions":
        if not self.check_deadlocks and self.record is None:
            raise ValueError(
                "disabling deadlock checking requires an exact upstream record"
            )
        if self.check_deadlocks and self.record is not None:
            raise ValueError(
                "a deadlock record is only allowed when check_deadlocks is false"
            )
        return self


class UpstreamSource(StrictModel):
    repository: AnyHttpUrl
    commit: str = Field(pattern=_COMMIT_PATTERN)
    root: str
    configs: list[str] = Field(default_factory=list)
    documents: list[str] = Field(min_length=1)
    module_search_paths: list[str] = Field(default_factory=list)
    external_sources: list[UpstreamExternalSource] = Field(default_factory=list)
    tlc: UpstreamTlcOptions | None = None
    license: UpstreamLicense

    _validate_root = field_validator("root")(_safe_relative_path)
    _validate_configs = field_validator("configs")(
        lambda values: [_safe_relative_path(value) for value in values]
    )
    _validate_documents = field_validator("documents")(
        lambda values: [_safe_relative_path(value) for value in values]
    )
    _validate_module_search_paths = field_validator("module_search_paths")(
        lambda values: [_safe_relative_path(value) for value in values]
    )

    @model_validator(mode="after")
    def validate_source_paths(self) -> "UpstreamSource":
        if not self.root.endswith(".tla"):
            raise ValueError("source.root must name a .tla file")
        if any(not path.endswith(".cfg") for path in self.configs):
            raise ValueError("source.configs entries must name .cfg files")
        paths = [
            self.root,
            *self.configs,
            *self.documents,
            self.license.upstream_path,
        ]
        if len(paths) != len(set(paths)):
            raise ValueError("source paths must be unique")
        source_ids = [source.source_id for source in self.external_sources]
        if len(source_ids) != len(set(source_ids)):
            raise ValueError("external source_id values must be unique")
        if (
            self.tlc is not None
            and self.tlc.record is not None
            and self.tlc.record.path not in self.documents
        ):
            raise ValueError("TLC record path must be listed in source.documents")
        return self

    @property
    def check_deadlocks(self) -> bool:
        return self.tlc is None or self.tlc.check_deadlocks


class SourceRecord(UpstreamSource):
    """The identity, revision, files, and license of the selected source."""

    source_id: str = Field(pattern=_SOURCE_ID_PATTERN)
    lineage: str = Field(min_length=1)


class UpstreamLocalFile(StrictModel):
    source_id: str = Field(default="primary", pattern=_SOURCE_ID_PATTERN)
    role: UpstreamFileRole
    upstream_path: str
    local_path: str
    sha256: str = Field(pattern=_SHA256_PATTERN)

    _validate_upstream_path = field_validator("upstream_path")(_safe_relative_path)
    _validate_local_path = field_validator("local_path")(_safe_relative_path)

    @model_validator(mode="after")
    def imported_files_live_under_upstream(self) -> "UpstreamLocalFile":
        if not PurePosixPath(self.local_path).is_relative_to("upstream"):
            raise ValueError("local_path must be under upstream/")
        if self.source_id != "primary":
            external_root = PurePosixPath("upstream", "external", self.source_id)
            if not PurePosixPath(self.local_path).is_relative_to(external_root):
                raise ValueError(
                    "external local_path must be under "
                    f"{external_root.as_posix()}/"
                )
        return self


class TaskSpec(StrictModel):
    schema_version: str = "1.0"
    task_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    prompt_version: str = Field(min_length=1)
    split: Split
    domain: Domain
    category: Category
    difficulty: Difficulty | None = None
    source_record: SourceRecord
    local_files: list[UpstreamLocalFile] = Field(default_factory=list)
    prompt_path: str = "prompt.md"
    constants: dict[str, Any] = Field(default_factory=dict)
    observable: ObservableInterface | None = None
    configurations: list[ModelConfiguration] = Field(default_factory=list)
    allowed_modules: list[str] = Field(default_factory=list)
    has_liveness: bool = False
    has_fault_model: bool = False
    multiphase: bool = False
    dataset_properties: DatasetProperties = Field(default_factory=DatasetProperties)
    curator_status: str = Field(
        pattern=r"^(inventoried|admitted|prompt_ready|planned|draft|audited|released)$"
    )
    notes: str = ""

    _validate_prompt_path = field_validator("prompt_path")(_safe_relative_path)

    @model_validator(mode="after")
    def validate_category_domain(self) -> "TaskSpec":
        expected_domain = _CATEGORY_DOMAIN[self.category]
        if self.domain != expected_domain:
            raise ValueError(
                f"category {self.category.value!r} requires domain "
                f"{expected_domain.value!r}"
            )
        return self

    @model_validator(mode="after")
    def validate_source_and_local_files(self) -> "TaskSpec":
        upstream_paths = [
            (item.source_id, item.upstream_path) for item in self.local_files
        ]
        local_paths = [item.local_path for item in self.local_files]
        if len(upstream_paths) != len(set(upstream_paths)):
            raise ValueError("local_files upstream_path values must be unique")
        if len(local_paths) != len(set(local_paths)):
            raise ValueError("local_files local_path values must be unique")
        declared_source_ids = {
            "primary",
            *(source.source_id for source in self.source_record.external_sources),
        }
        undeclared_source_ids = sorted(
            {item.source_id for item in self.local_files}.difference(
                declared_source_ids
            )
        )
        if undeclared_source_ids:
            raise ValueError(
                "local_files use undeclared source_id values: "
                + ", ".join(undeclared_source_ids)
            )
        if self.curator_status != "inventoried":
            expected = {
                ("primary", self.source_record.root),
                *(("primary", path) for path in self.source_record.configs),
                *(("primary", path) for path in self.source_record.documents),
                ("primary", self.source_record.license.upstream_path),
            }
            for external in self.source_record.external_sources:
                expected.update(
                    (external.source_id, path) for path in external.modules
                )
                expected.add((external.source_id, external.license.upstream_path))
                for module in external.modules:
                    matches = [
                        item
                        for item in self.local_files
                        if item.source_id == external.source_id
                        and item.upstream_path == module
                        and item.role == UpstreamFileRole.EXTERNAL_DEPENDENCY
                    ]
                    if len(matches) != 1:
                        raise ValueError(
                            "external module must have exactly one local file "
                            f"with role=external_dependency: "
                            f"{external.source_id}:{module}"
                        )
                licenses = [
                    item
                    for item in self.local_files
                    if item.source_id == external.source_id
                    and item.upstream_path == external.license.upstream_path
                    and item.role == UpstreamFileRole.EXTERNAL_LICENSE
                ]
                if len(licenses) != 1:
                    raise ValueError(
                        "external license must have exactly one local file "
                        f"with role=external_license: {external.source_id}:"
                        f"{external.license.upstream_path}"
                    )
            missing = sorted(expected.difference(upstream_paths))
            if missing:
                raise ValueError(
                    "imported task is missing declared upstream files: "
                    + ", ".join(f"{source_id}:{path}" for source_id, path in missing)
                )
            roots = [
                item
                for item in self.local_files
                if item.source_id == "primary"
                if item.upstream_path == self.source_record.root
                and item.role == UpstreamFileRole.ROOT
            ]
            if len(roots) != 1:
                raise ValueError(
                    "source root must have exactly one local file with role=root"
                )
        return self

    @model_validator(mode="after")
    def validate_configs_and_liveness(self) -> "TaskSpec":
        ids = [x.id for x in self.configurations]
        if len(ids) != len(set(ids)):
            raise ValueError("configuration IDs must be unique")
        if self.curator_status not in EARLY_CURATOR_STATUSES:
            if self.observable is None:
                raise ValueError(
                    "an observable interface is required once a task leaves "
                    "the early intake statuses"
                )
            kinds = {x.kind for x in self.configurations}
            if not {"small", "medium", "edge"}.issubset(kinds):
                raise ValueError(
                    "small, medium, and edge configurations are required "
                    "once a task leaves the early intake statuses"
                )
        if self.has_liveness:
            required = set(self.observable.required_operators) if self.observable else set()
            if "Liveness" not in required:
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
