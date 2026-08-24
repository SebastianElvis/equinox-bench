from __future__ import annotations

from tla_toolkit.process import ProcessResult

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
# numeric (for example, the source module ``2PCwithBTM``). Keep this
# grammar separate from operator and constant identifiers.
ModuleIdentifier = Annotated[
    str,
    Field(
        pattern=(
            r"^(?:[A-Za-z][A-Za-z0-9_]*|[0-9]+[A-Za-z_][A-Za-z0-9_]*)$"
        )
    ),
]
# A TLA+ name holds letters, digits, and underscores, and it carries at least
# one letter. A PlusCal translation uses the whole grammar: a name may start
# with a digit (``2avSent`` in the pinned Byzantine Paxos source) or with an
# underscore (``_acked`` in the pinned KRaft source). Keep this wider grammar
# limited to state-variable fields.
StateIdentifier = Annotated[
    str,
    Field(pattern=r"^[A-Za-z0-9_]*[A-Za-z][A-Za-z0-9_]*$"),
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
    bounded_behavior_comparison: DatasetPropertyState = DatasetPropertyState.UNKNOWN
    task_definition: DatasetPropertyState = DatasetPropertyState.UNKNOWN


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


#: The reader-facing name of each protocol family. The paper tables and the
#: paper figures both read this map, so one family carries one name.
CATEGORY_LABELS = {
    Category.CONSENSUS_SMR: "Consensus and SMR",
    Category.BYZANTINE_AGREEMENT_BROADCAST: "Byzantine agreement",
    Category.ELECTION_MEMBERSHIP_CLOCKS_SNAPSHOTS_TERMINATION: (
        "Election and termination"
    ),
    Category.TRANSACTIONS_STORAGE_REPLICATION_CONSISTENCY: (
        "Storage and replication"
    ),
    Category.RECONFIGURATION_TOPOLOGY_COORDINATION: "Reconfiguration",
    Category.MUTUAL_EXCLUSION_LOCKS: "Mutual exclusion",
    Category.CONCURRENT_DATA_STRUCTURES: "Data structures",
    Category.SCHEDULING_WORK_STEALING_BARRIERS: "Scheduling and barriers",
    Category.MEMORY_RECLAMATION: "Memory reclamation",
    Category.PERSISTENT_RECOVERABLE_CONCURRENCY: "Recoverable concurrency",
    Category.WEAK_MEMORY: "Weak memory",
    Category.CONCURRENT_TRANSACTIONS_MISC: "Concurrent transactions",
}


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


def safe_relative_path(value: str) -> str:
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


class InterfaceRecord(StrictModel):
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

    _validate_config = field_validator("config")(safe_relative_path)


# A task moves through one ordered set of work statuses. The early statuses
# cover stage 1 and the start of stage 2: pin a source, validate it, and write a prompt. One
# command runs all of stage 1, so "source_validated" covers the import and the
# bounded execution together. A task only needs full curation (three
# configurations and a behavior contract) once it reaches "draft" or
# later. "eval_ready" (a candidate that passed intake validation checks)
# has the same status as "planned" (ready to enter full curation) rather
# than as a separate status, so no additional pattern value is needed for it.
EARLY_CURATOR_STATUSES = frozenset({"inventoried", "source_validated", "prompt_ready"})

_COMMIT_PATTERN = r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$"
_SHA256_PATTERN = r"^[0-9a-f]{64}$"
_SOURCE_ID_PATTERN = r"^[a-z][a-z0-9-]*$"


class SourceFileRole(StrEnum):
    ROOT = "root"
    DEPENDENCY = "dependency"
    CONFIG = "config"
    DOCUMENT = "document"
    LICENSE = "license"
    EXTERNAL_DEPENDENCY = "external_dependency"
    EXTERNAL_LICENSE = "external_license"


class SourceLicense(StrictModel):
    identifier: str = Field(min_length=1)
    url: AnyHttpUrl
    source_path: str

    _validate_path = field_validator("source_path")(safe_relative_path)


class ExternalSource(StrictModel):
    """An immutable, separately licensed TLA+ module dependency."""

    source_id: str = Field(pattern=_SOURCE_ID_PATTERN)
    repository: AnyHttpUrl
    commit: str = Field(pattern=_COMMIT_PATTERN)
    modules: list[str] = Field(min_length=1)
    license: SourceLicense

    _validate_modules = field_validator("modules")(
        lambda values: [safe_relative_path(value) for value in values]
    )

    @model_validator(mode="after")
    def validate_external_paths(self) -> "ExternalSource":
        if self.source_id == "primary":
            raise ValueError("external source_id may not be 'primary'")
        if any(not path.endswith(".tla") for path in self.modules):
            raise ValueError("external modules entries must name .tla files")
        if len(self.modules) != len(set(self.modules)):
            raise ValueError("external modules entries must be unique")
        if self.license.source_path in self.modules:
            raise ValueError("external license path must differ from module paths")
        return self


class SourceLineRecord(StrictModel):
    """A line range in an immutable source document."""

    path: str
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)

    _validate_path = field_validator("path")(safe_relative_path)

    @model_validator(mode="after")
    def validate_line_range(self) -> "SourceLineRecord":
        if self.line_end < self.line_start:
            raise ValueError("line_end must be greater than or equal to line_start")
        return self


class SourceTlcOptions(StrictModel):
    """Source-declared TLC options with an auditable source record."""

    check_deadlocks: bool = True
    record: SourceLineRecord | None = None

    @model_validator(mode="after")
    def require_record_for_disabled_check(self) -> "SourceTlcOptions":
        if not self.check_deadlocks and self.record is None:
            raise ValueError(
                "disabling deadlock checking requires an exact source record"
            )
        if self.check_deadlocks and self.record is not None:
            raise ValueError(
                "a deadlock record is only allowed when check_deadlocks is false"
            )
        return self


class SourceDefinition(StrictModel):
    repository: AnyHttpUrl
    commit: str = Field(pattern=_COMMIT_PATTERN)
    root: str
    configs: list[str] = Field(default_factory=list)
    documents: list[str] = Field(min_length=1)
    module_search_paths: list[str] = Field(default_factory=list)
    external_sources: list[ExternalSource] = Field(default_factory=list)
    tlc: SourceTlcOptions | None = None
    license: SourceLicense

    _validate_root = field_validator("root")(safe_relative_path)
    _validate_configs = field_validator("configs")(
        lambda values: [safe_relative_path(value) for value in values]
    )
    _validate_documents = field_validator("documents")(
        lambda values: [safe_relative_path(value) for value in values]
    )
    _validate_module_search_paths = field_validator("module_search_paths")(
        lambda values: [safe_relative_path(value) for value in values]
    )

    @model_validator(mode="after")
    def validate_source_paths(self) -> "SourceDefinition":
        if not self.root.endswith(".tla"):
            raise ValueError("source.root must name a .tla file")
        if any(not path.endswith(".cfg") for path in self.configs):
            raise ValueError("source.configs entries must name .cfg files")
        paths = [
            self.root,
            *self.configs,
            *self.documents,
            self.license.source_path,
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


class SourceRecord(SourceDefinition):
    """The identity, revision, files, and license of the selected source."""

    source_id: str = Field(pattern=_SOURCE_ID_PATTERN)
    lineage: str = Field(min_length=1)


class LocalSourceFile(StrictModel):
    source_id: str = Field(default="primary", pattern=_SOURCE_ID_PATTERN)
    role: SourceFileRole
    source_path: str
    local_path: str
    sha256: str = Field(pattern=_SHA256_PATTERN)

    _validate_source_path = field_validator("source_path")(safe_relative_path)
    _validate_local_path = field_validator("local_path")(safe_relative_path)

    @model_validator(mode="after")
    def imported_files_live_under_source_directory(self) -> "LocalSourceFile":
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


class CuratorModelFile(StrictModel):
    """One curator-written model file that the bounded execution reads.

    A pinned source does not always ship a runnable model. It can ship no
    configuration at all, or a configuration whose overrides need a name that
    the source modules do not bring into scope. TLA+ answers both with a model
    module that extends the specification, and upstream projects commit such a
    module themselves.

    This record keeps that file outside `upstream/`, so the imported bytes stay
    exactly as the source published them and a reader can always see which file
    a curator wrote. The hash makes the file part of the bounded-execution
    record, so a later edit makes the record stale.
    """

    role: Literal["module", "config"]
    local_path: str
    sha256: str = Field(pattern=_SHA256_PATTERN)

    _validate_local_path = field_validator("local_path")(safe_relative_path)

    @model_validator(mode="after")
    def curator_files_live_outside_the_source_directory(self) -> "CuratorModelFile":
        path = PurePosixPath(self.local_path)
        if path.is_relative_to("upstream"):
            raise ValueError(
                "a curator model file may not live under upstream/, "
                "because those bytes belong to the pinned source"
            )
        if not path.is_relative_to("analysis/model"):
            raise ValueError("local_path must be under analysis/model/")
        suffix = ".tla" if self.role == "module" else ".cfg"
        if path.suffix != suffix:
            raise ValueError(f"a {self.role} must use the {suffix} suffix")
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
    local_files: list[LocalSourceFile] = Field(default_factory=list)
    #: Model files that a curator wrote so the pinned source can execute. They
    #: never replace an imported file, and they never change one.
    curator_model: list[CuratorModelFile] = Field(default_factory=list)
    prompt_path: str = "task-input/prompt.md"
    constants: dict[str, Any] = Field(default_factory=dict)
    observable: ObservableInterface | None = None
    configurations: list[ModelConfiguration] = Field(default_factory=list)
    allowed_modules: list[str] = Field(default_factory=list)
    has_liveness: bool = False
    has_fault_model: bool = False
    multiphase: bool = False
    dataset_properties: DatasetProperties = Field(default_factory=DatasetProperties)
    curator_status: str = Field(
        pattern=(
            r"^(inventoried|source_validated|prompt_ready|planned|draft|audited|"
            r"released)$"
        )
    )
    notes: str = ""

    _validate_prompt_path = field_validator("prompt_path")(safe_relative_path)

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
        source_paths = [
            (item.source_id, item.source_path) for item in self.local_files
        ]
        local_paths = [item.local_path for item in self.local_files]
        if len(source_paths) != len(set(source_paths)):
            raise ValueError("local_files source_path values must be unique")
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
                ("primary", self.source_record.license.source_path),
            }
            for external in self.source_record.external_sources:
                expected.update(
                    (external.source_id, path) for path in external.modules
                )
                expected.add((external.source_id, external.license.source_path))
                for module in external.modules:
                    matches = [
                        item
                        for item in self.local_files
                        if item.source_id == external.source_id
                        and item.source_path == module
                        and item.role == SourceFileRole.EXTERNAL_DEPENDENCY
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
                    and item.source_path == external.license.source_path
                    and item.role == SourceFileRole.EXTERNAL_LICENSE
                ]
                if len(licenses) != 1:
                    raise ValueError(
                        "external license must have exactly one local file "
                        f"with role=external_license: {external.source_id}:"
                        f"{external.license.source_path}"
                    )
            missing = sorted(expected.difference(source_paths))
            if missing:
                raise ValueError(
                    "imported task is missing declared source files: "
                    + ", ".join(f"{source_id}:{path}" for source_id, path in missing)
                )
            roots = [
                item
                for item in self.local_files
                if item.source_id == "primary"
                if item.source_path == self.source_record.root
                and item.role == SourceFileRole.ROOT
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
    schema_version: Literal["1.0"] = "1.0"
    entry_module: Identifier = "Solution"
    configurations: list[str] = Field(
        default_factory=lambda: ["Solution.cfg"],
        min_length=1,
        max_length=1,
    )
    auxiliary_files: list[str] = Field(default_factory=list)

    @field_validator("configurations", "auxiliary_files")
    @classmethod
    def safe_paths(cls, values: list[str]) -> list[str]:
        return [safe_relative_path(value) for value in values]

    @model_validator(mode="after")
    def unique_file_roles(self) -> "SubmissionManifest":
        """Require one configuration and one role for each declared file."""

        configuration = self.configurations[0]
        if PurePosixPath(configuration).suffix.lower() != ".cfg":
            raise ValueError("the submission configuration must use .cfg")
        declared = [*self.configurations, *self.auxiliary_files]
        if len(declared) != len(set(declared)):
            raise ValueError("submission file paths must be unique")
        reserved = {"Solution.tla", "submission.json"}
        if reserved.intersection(self.auxiliary_files):
            raise ValueError("an auxiliary file uses a reserved core path")
        return self


# `ProcessResult` lives in the shared TLA+ package, and is re-exported here
# so existing readers keep one import path.
