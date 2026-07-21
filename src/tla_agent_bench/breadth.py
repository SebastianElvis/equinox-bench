from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
from enum import StrEnum
from pathlib import Path, PurePosixPath
from typing import Any

import yaml
from pydantic import AnyHttpUrl, ConfigDict, BaseModel, Field, field_validator, model_validator

from .io import load_model
from .models import Domain


_COMMIT_PATTERN = r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$"
_SHA256_PATTERN = r"^[0-9a-f]{64}$"
_TASK_ID_PATTERN = r"^[a-z0-9][a-z0-9-]*$"
_SOURCE_ID_PATTERN = r"^[a-z][a-z0-9-]*$"
_PROMPT_REQUIRED_SECTIONS = (
    "Model",
    "State",
    "Transitions",
    "Faults",
    "Fairness",
    "Properties",
    "Observable Interface",
    "Deliverables",
    "Provenance",
)
_PROMPT_INTERACTION_SECTIONS = ("Communication", "Shared-memory interaction")

# Modules actually present in the pinned TLA+ Tools 1.7.4 JAR.  In particular,
# Functions, Json, and TLCExt are not bundled in that artifact and must resolve
# from a pinned source just like every other non-standard module.
STANDARD_MODULES = frozenset(
    {
        "Bags",
        "FiniteSets",
        "Integers",
        "Naturals",
        "Randomization",
        "RealTime",
        "Reals",
        "Sequences",
        "TLC",
        "Toolbox",
    }
)


def _safe_relative_path(value: str) -> str:
    path = PurePosixPath(value)
    if "\\" in value or path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError("path must be non-empty, relative, and may not contain '..'")
    return value


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BreadthStatus(StrEnum):
    INVENTORIED = "inventoried"
    IMPORTED = "imported"
    SMOKE_VALIDATED = "smoke_validated"
    PROMPT_READY = "prompt_ready"
    EVAL_READY = "eval_ready"
    REJECTED = "rejected"


class BreadthCategory(StrEnum):
    """Closed taxonomy matching the benchmark's predeclared 150-task quotas."""

    CONSENSUS_SMR = "consensus_smr"
    BYZANTINE_AGREEMENT_BROADCAST = "byzantine_agreement_broadcast"
    ELECTION_MEMBERSHIP_CLOCKS_SNAPSHOTS_TERMINATION = (
        "election_membership_clocks_snapshots_termination"
    )
    TRANSACTIONS_STORAGE_REPLICATION_CONSISTENCY = (
        "transactions_storage_replication_consistency"
    )
    RECONFIGURATION_TOPOLOGY_COORDINATION = (
        "reconfiguration_topology_coordination"
    )
    MUTUAL_EXCLUSION_LOCKS = "mutual_exclusion_locks"
    CONCURRENT_DATA_STRUCTURES = "concurrent_data_structures"
    SCHEDULING_WORK_STEALING_BARRIERS = (
        "scheduling_work_stealing_barriers"
    )
    MEMORY_RECLAMATION = "memory_reclamation"
    PERSISTENT_RECOVERABLE_CONCURRENCY = "persistent_recoverable_concurrency"
    WEAK_MEMORY = "weak_memory"
    CONCURRENT_TRANSACTIONS_MISC = "concurrent_transactions_misc"


_CATEGORY_DOMAIN = {
    **{
        category: Domain.DISTRIBUTED
        for category in (
            BreadthCategory.CONSENSUS_SMR,
            BreadthCategory.BYZANTINE_AGREEMENT_BROADCAST,
            BreadthCategory.ELECTION_MEMBERSHIP_CLOCKS_SNAPSHOTS_TERMINATION,
            BreadthCategory.TRANSACTIONS_STORAGE_REPLICATION_CONSISTENCY,
            BreadthCategory.RECONFIGURATION_TOPOLOGY_COORDINATION,
        )
    },
    **{
        category: Domain.CONCURRENT
        for category in (
            BreadthCategory.MUTUAL_EXCLUSION_LOCKS,
            BreadthCategory.CONCURRENT_DATA_STRUCTURES,
            BreadthCategory.SCHEDULING_WORK_STEALING_BARRIERS,
            BreadthCategory.MEMORY_RECLAMATION,
            BreadthCategory.PERSISTENT_RECOVERABLE_CONCURRENCY,
            BreadthCategory.WEAK_MEMORY,
            BreadthCategory.CONCURRENT_TRANSACTIONS_MISC,
        )
    },
}


class BreadthFileRole(StrEnum):
    ROOT = "root"
    DEPENDENCY = "dependency"
    CONFIG = "config"
    DOCUMENT = "document"
    LICENSE = "license"
    EXTERNAL_DEPENDENCY = "external_dependency"
    EXTERNAL_LICENSE = "external_license"


class BreadthLicense(StrictModel):
    identifier: str = Field(min_length=1)
    url: AnyHttpUrl
    upstream_path: str

    _validate_path = field_validator("upstream_path")(_safe_relative_path)


class BreadthExternalSource(StrictModel):
    """An immutable, separately licensed TLA+ module dependency."""

    source_id: str = Field(pattern=_SOURCE_ID_PATTERN)
    repository: AnyHttpUrl
    commit: str = Field(pattern=_COMMIT_PATTERN)
    modules: list[str] = Field(min_length=1)
    license: BreadthLicense

    _validate_modules = field_validator("modules")(
        lambda values: [_safe_relative_path(value) for value in values]
    )

    @model_validator(mode="after")
    def validate_external_paths(self) -> "BreadthExternalSource":
        if self.source_id == "primary":
            raise ValueError("external source_id may not be 'primary'")
        if any(not path.endswith(".tla") for path in self.modules):
            raise ValueError("external modules entries must name .tla files")
        if len(self.modules) != len(set(self.modules)):
            raise ValueError("external modules entries must be unique")
        if self.license.upstream_path in self.modules:
            raise ValueError("external license path must differ from module paths")
        return self


class BreadthSourceLineEvidence(StrictModel):
    """A line range in an immutable upstream document."""

    path: str
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)

    _validate_path = field_validator("path")(_safe_relative_path)

    @model_validator(mode="after")
    def validate_line_range(self) -> "BreadthSourceLineEvidence":
        if self.line_end < self.line_start:
            raise ValueError("line_end must be greater than or equal to line_start")
        return self


class BreadthTlcOptions(StrictModel):
    """Source-declared TLC options with auditable upstream evidence."""

    check_deadlocks: bool = True
    evidence: BreadthSourceLineEvidence | None = None

    @model_validator(mode="after")
    def require_evidence_for_disabled_check(self) -> "BreadthTlcOptions":
        if not self.check_deadlocks and self.evidence is None:
            raise ValueError(
                "disabling deadlock checking requires exact upstream evidence"
            )
        if self.check_deadlocks and self.evidence is not None:
            raise ValueError(
                "deadlock evidence is only allowed when check_deadlocks is false"
            )
        return self


class BreadthSource(StrictModel):
    repository: AnyHttpUrl
    commit: str = Field(pattern=_COMMIT_PATTERN)
    root: str
    configs: list[str] = Field(default_factory=list)
    documents: list[str] = Field(min_length=1)
    module_search_paths: list[str] = Field(default_factory=list)
    external_sources: list[BreadthExternalSource] = Field(default_factory=list)
    tlc: BreadthTlcOptions | None = None
    license: BreadthLicense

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
    def validate_source_paths(self) -> "BreadthSource":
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
            and self.tlc.evidence is not None
            and self.tlc.evidence.path not in self.documents
        ):
            raise ValueError(
                "TLC evidence path must be listed in source.documents"
            )
        return self

    @property
    def check_deadlocks(self) -> bool:
        return self.tlc is None or self.tlc.check_deadlocks


class BreadthLocalFile(StrictModel):
    source_id: str = Field(default="primary", pattern=_SOURCE_ID_PATTERN)
    role: BreadthFileRole
    upstream_path: str
    local_path: str
    sha256: str = Field(pattern=_SHA256_PATTERN)

    _validate_upstream_path = field_validator("upstream_path")(_safe_relative_path)
    _validate_local_path = field_validator("local_path")(_safe_relative_path)

    @model_validator(mode="after")
    def imported_files_live_under_upstream(self) -> "BreadthLocalFile":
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


class BreadthTask(StrictModel):
    """Artifact-only intake record used to fill the broad 150-task pilot."""

    schema_version: str = Field(default="1.0", pattern=r"^1\.0$")
    task_id: str = Field(pattern=_TASK_ID_PATTERN)
    domain: Domain
    category: BreadthCategory
    source: BreadthSource
    local_files: list[BreadthLocalFile] = Field(default_factory=list)
    prompt_path: str
    status: BreadthStatus
    notes: str = ""

    _validate_prompt_path = field_validator("prompt_path")(_safe_relative_path)

    @model_validator(mode="after")
    def validate_inventory(self) -> "BreadthTask":
        expected_domain = _CATEGORY_DOMAIN[self.category]
        if self.domain != expected_domain:
            raise ValueError(
                f"category {self.category.value!r} requires domain "
                f"{expected_domain.value!r}"
            )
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
            *(source.source_id for source in self.source.external_sources),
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

        if self.status not in {BreadthStatus.INVENTORIED, BreadthStatus.REJECTED}:
            expected = {
                ("primary", self.source.root),
                *(("primary", path) for path in self.source.configs),
                *(("primary", path) for path in self.source.documents),
                ("primary", self.source.license.upstream_path),
            }
            for external in self.source.external_sources:
                expected.update(
                    (external.source_id, path) for path in external.modules
                )
                expected.add(
                    (external.source_id, external.license.upstream_path)
                )
                for module in external.modules:
                    matches = [
                        item
                        for item in self.local_files
                        if item.source_id == external.source_id
                        and item.upstream_path == module
                        and item.role == BreadthFileRole.EXTERNAL_DEPENDENCY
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
                    and item.role == BreadthFileRole.EXTERNAL_LICENSE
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
                if item.upstream_path == self.source.root
                and item.role == BreadthFileRole.ROOT
            ]
            if len(roots) != 1:
                raise ValueError("source root must have exactly one local file with role=root")
        return self


def _resolve_inside(root: Path, relative: str, *, label: str) -> Path:
    resolved_root = root.resolve()
    resolved = (resolved_root / relative).resolve()
    try:
        resolved.relative_to(resolved_root)
    except ValueError as exc:
        raise ValueError(f"{label} path escapes package root: {relative}") from exc
    return resolved


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_prompt_contract(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    headings = re.findall(r"(?im)^##\s+(.+?)\s*$", text)
    normalized = [heading.casefold() for heading in headings]
    missing = [
        section
        for section in _PROMPT_REQUIRED_SECTIONS
        if normalized.count(section.casefold()) != 1
    ]
    interaction_count = sum(
        normalized.count(section.casefold())
        for section in _PROMPT_INTERACTION_SECTIONS
    )
    if missing or interaction_count != 1:
        details = []
        if missing:
            details.append(
                "required sections must appear exactly once: " + ", ".join(missing)
            )
        if interaction_count != 1:
            details.append(
                "exactly one interaction section is required: Communication "
                "or Shared-memory interaction"
            )
        raise ValueError("invalid prompt contract: " + "; ".join(details))
    if "```" in text:
        raise ValueError(
            "invalid prompt contract: fenced code is forbidden in NL task prompts"
        )


def validate_breadth_task(
    manifest_path: Path, *, package_root: Path | None = None
) -> tuple[BreadthTask, dict[str, Any]]:
    task = load_model(manifest_path, BreadthTask)
    root = package_root or manifest_path.parent

    for item in task.local_files:
        path = _resolve_inside(root, item.local_path, label="local file")
        if not path.is_file():
            raise ValueError(f"local file does not exist: {item.local_path}")
        actual = sha256_file(path)
        if actual != item.sha256:
            raise ValueError(
                f"SHA-256 mismatch for {item.local_path}: "
                f"expected {item.sha256}, got {actual}"
            )

    tlc_options = task.source.tlc
    if (
        task.status not in {BreadthStatus.INVENTORIED, BreadthStatus.REJECTED}
        and tlc_options is not None
        and tlc_options.evidence is not None
    ):
        evidence = tlc_options.evidence
        matches = [
            item
            for item in task.local_files
            if item.source_id == "primary"
            and item.role == BreadthFileRole.DOCUMENT
            and item.upstream_path == evidence.path
        ]
        if len(matches) != 1:
            raise ValueError(
                "TLC evidence must have exactly one imported document"
            )
        evidence_path = _resolve_inside(
            root, matches[0].local_path, label="TLC evidence"
        )
        line_count = len(evidence_path.read_text(encoding="utf-8").splitlines())
        if evidence.line_end > line_count:
            raise ValueError(
                "TLC evidence line range exceeds the imported document"
            )

    if task.status in {BreadthStatus.PROMPT_READY, BreadthStatus.EVAL_READY}:
        prompt = _resolve_inside(root, task.prompt_path, label="prompt")
        if not prompt.is_file():
            raise ValueError(f"prompt does not exist: {task.prompt_path}")
        _validate_prompt_contract(prompt)

    return task, {
        "valid": True,
        "task_id": task.task_id,
        "status": task.status.value,
        "files_verified": len(task.local_files),
        "has_upstream_config": bool(task.source.configs),
        "prompt_verified": task.status
        in {BreadthStatus.PROMPT_READY, BreadthStatus.EVAL_READY},
    }


_EXTENDS_RE = re.compile(r"(?m)^\s*EXTENDS\s+([^\n]+)")
_INSTANCE_RE = re.compile(r"\bINSTANCE\s+([A-Za-z][A-Za-z0-9_]*)")
_MODULE_NAME_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
_MODULE_HEADER_RE = re.compile(
    r"(?m)^\s*-{4,}\s*MODULE\s+([A-Za-z][A-Za-z0-9_]*)\s*-{4,}\s*$"
)
_MODULE_END_RE = re.compile(r"(?m)^\s*={4,}\s*$")


def _strip_tla_comments_and_strings(text: str) -> str:
    """Blank comments/strings while retaining newlines for declaration matching."""

    output: list[str] = []
    index = 0
    block_depth = 0
    in_string = False
    while index < len(text):
        pair = text[index : index + 2]
        char = text[index]
        if block_depth:
            if pair == "(*":
                block_depth += 1
                output.extend("  ")
                index += 2
            elif pair == "*)":
                block_depth -= 1
                output.extend("  ")
                index += 2
            else:
                output.append("\n" if char == "\n" else " ")
                index += 1
        elif in_string:
            if char == "\\" and index + 1 < len(text):
                output.extend("  ")
                index += 2
            elif char == '"':
                in_string = False
                output.append(" ")
                index += 1
            else:
                output.append("\n" if char == "\n" else " ")
                index += 1
        elif pair == "\\*":
            newline = text.find("\n", index)
            if newline == -1:
                output.extend(" " * (len(text) - index))
                break
            output.extend(" " * (newline - index))
            index = newline
        elif pair == "(*":
            block_depth = 1
            output.extend("  ")
            index += 2
        elif char == '"':
            in_string = True
            output.append(" ")
            index += 1
        else:
            output.append(char)
            index += 1
    return "".join(output)


def _module_references(text: str) -> set[str]:
    stripped = _strip_tla_comments_and_strings(text)
    header = _MODULE_HEADER_RE.search(stripped)
    if header is None:
        raise ValueError("TLA+ module header not found")
    end = _MODULE_END_RE.search(stripped, header.end())
    if end is None:
        raise ValueError("TLA+ module terminator not found")
    body = stripped[header.end() : end.start()]
    names = set(_INSTANCE_RE.findall(body))
    lines = body.splitlines()
    for index, line in enumerate(lines):
        match = _EXTENDS_RE.match(line)
        if match is None:
            continue
        declaration = match.group(1)
        while declaration.rstrip().endswith(",") and index + 1 < len(lines):
            continuation = lines[index + 1].strip()
            if not continuation or not re.fullmatch(
                r"[A-Za-z][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z][A-Za-z0-9_]*)*\s*,?",
                continuation,
            ):
                break
            declaration += " " + continuation
            index += 1
        names.update(_MODULE_NAME_RE.findall(declaration))
    # A TLA+ file may define nested modules and instantiate them from its outer
    # module (for example, `INSTANCE Inner`).  Those names are provided by the
    # same immutable source file, not by a separately maintained dependency.
    locally_defined = set(_MODULE_HEADER_RE.findall(body))
    return names.difference(STANDARD_MODULES).difference(locally_defined)


def _find_module(
    checkout: Path,
    importer: Path,
    name: str,
    module_search_paths: tuple[Path, ...],
    external_modules: dict[str, Path],
    allowed_external_paths: frozenset[Path],
) -> Path:
    sibling = importer.parent / f"{name}.tla"
    if sibling.is_file() and (
        sibling.resolve().is_relative_to(checkout)
        or sibling.resolve() in allowed_external_paths
    ):
        return sibling
    search_matches = [
        directory / f"{name}.tla"
        for directory in module_search_paths
        if (directory / f"{name}.tla").is_file()
    ]
    if len(search_matches) == 1:
        return search_matches[0]
    if len(search_matches) > 1:
        rendered = ", ".join(
            path.relative_to(checkout).as_posix() for path in search_matches
        )
        raise ValueError(f"ambiguous imported module {name!r}: {rendered}")
    external = external_modules.get(name)
    if external is not None:
        return external
    matches = sorted(checkout.rglob(f"{name}.tla"))
    if not matches:
        raise ValueError(f"cannot resolve imported module {name!r} from {importer}")
    if len(matches) > 1:
        rendered = ", ".join(path.relative_to(checkout).as_posix() for path in matches)
        raise ValueError(f"ambiguous imported module {name!r}: {rendered}")
    return matches[0]


def dependency_closure(
    checkout: Path,
    root_relative: str,
    *,
    module_search_paths: list[str] | None = None,
    external_modules: dict[str, Path] | None = None,
) -> list[Path]:
    """Return the upstream TLA+ dependency closure without rewriting any file."""

    checkout = checkout.resolve()
    root = _resolve_inside(checkout, root_relative, label="source root")
    search_directories = tuple(
        _resolve_inside(checkout, relative, label="module search")
        for relative in (module_search_paths or [])
    )
    if any(not directory.is_dir() for directory in search_directories):
        raise ValueError("every module_search_paths entry must be a directory")
    if not root.is_file():
        raise ValueError(f"source root does not exist: {root_relative}")
    pending = [root]
    external = {
        name: path.resolve() for name, path in (external_modules or {}).items()
    }
    allowed_external_paths = frozenset(external.values())
    visited: set[Path] = set()
    while pending:
        module = pending.pop()
        if module in visited:
            continue
        visited.add(module)
        text = module.read_text(encoding="utf-8")
        for name in sorted(_module_references(text)):
            dependency = _find_module(
                checkout,
                module,
                name,
                search_directories,
                external,
                allowed_external_paths,
            ).resolve()
            if (
                not dependency.is_relative_to(checkout)
                and dependency not in allowed_external_paths
            ):
                raise ValueError(f"dependency escapes pinned sources: {dependency}")
            if dependency not in visited:
                pending.append(dependency)
    return sorted(visited)


def config_entry_module(
    root_relative: str,
    config_relative: str,
    module_relatives: set[str] | frozenset[str],
) -> str:
    """Resolve a config to an exact source module without guessing semantics.

    TLA+ repositories commonly keep ``Test1.cfg`` beside a ``Test1.tla``
    model-checking wrapper. When that exact sibling is present in the pinned
    source set, the config belongs to the wrapper. Otherwise the config is
    applied to the task's declared root module. No source content is created.
    """

    root = PurePosixPath(root_relative)
    config = PurePosixPath(config_relative)
    if root.is_absolute() or config.is_absolute():
        raise ValueError("root and config paths must be relative")
    if ".." in root.parts or ".." in config.parts:
        raise ValueError("root and config paths may not contain '..'")
    sibling = config.with_suffix(".tla").as_posix()
    return sibling if sibling in module_relatives else root.as_posix()


def import_breadth_task(
    manifest_path: Path,
    *,
    checkout: Path,
    output: Path,
    external_checkouts: dict[str, Path] | None = None,
) -> tuple[BreadthTask, dict[str, Any]]:
    """Copy a declared upstream artifact and dependency closure byte-for-byte."""

    task = load_model(manifest_path, BreadthTask)
    if task.status != BreadthStatus.INVENTORIED:
        raise ValueError("import input must have status=inventoried")
    if task.local_files:
        raise ValueError("import input may not predeclare local_files")

    checkout = checkout.resolve()
    if output.exists():
        raise ValueError(f"output already exists: {output}")
    if not (checkout / ".git").exists():
        raise ValueError("checkout must be a Git working tree")
    actual_commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=checkout,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if actual_commit != task.source.commit:
        raise ValueError(
            f"checkout commit mismatch: expected {task.source.commit}, got {actual_commit}"
        )

    supplied_external = external_checkouts or {}
    declared_ids = {source.source_id for source in task.source.external_sources}
    unknown_ids = sorted(set(supplied_external).difference(declared_ids))
    if unknown_ids:
        raise ValueError(
            "external checkout supplied for undeclared source: "
            + ", ".join(unknown_ids)
        )
    missing_ids = sorted(declared_ids.difference(supplied_external))
    if missing_ids:
        raise ValueError(
            "missing external checkout: " + ", ".join(missing_ids)
        )

    external_roots: dict[str, Path] = {}
    external_modules: dict[str, Path] = {}
    external_paths: dict[Path, tuple[str, str]] = {}
    for source in task.source.external_sources:
        external_root = supplied_external[source.source_id].resolve()
        if not (external_root / ".git").exists():
            raise ValueError(
                f"external checkout {source.source_id!r} must be a Git working tree"
            )
        external_commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=external_root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        if external_commit != source.commit:
            raise ValueError(
                f"external checkout {source.source_id!r} commit mismatch: "
                f"expected {source.commit}, got {external_commit}"
            )
        external_roots[source.source_id] = external_root
        for relative in source.modules:
            path = _resolve_inside(
                external_root, relative, label=f"external {source.source_id}"
            )
            if not path.is_file():
                raise ValueError(
                    f"external module does not exist: {source.source_id}:{relative}"
                )
            stripped = _strip_tla_comments_and_strings(
                path.read_text(encoding="utf-8")
            )
            header = _MODULE_HEADER_RE.search(stripped)
            if header is None:
                raise ValueError(
                    f"external TLA+ module header not found: "
                    f"{source.source_id}:{relative}"
                )
            module_name = header.group(1)
            if module_name in external_modules:
                raise ValueError(
                    f"duplicate external module name {module_name!r}"
                )
            external_modules[module_name] = path
            external_paths[path] = (source.source_id, relative)

    source_modules = {
        path.relative_to(checkout).as_posix()
        for path in checkout.rglob("*.tla")
        if path.is_file()
    }
    entry_roots = {task.source.root}
    entry_roots.update(
        config_entry_module(task.source.root, config, source_modules)
        for config in task.source.configs
    )
    closure_set: set[Path] = set()
    for entry_root in sorted(entry_roots):
        closure_set.update(
            dependency_closure(
                checkout,
                entry_root,
                module_search_paths=task.source.module_search_paths,
                external_modules=external_modules,
            )
        )
    closure = sorted(closure_set)
    declared: list[tuple[BreadthFileRole, str]] = [
        (BreadthFileRole.CONFIG, path) for path in task.source.configs
    ]
    declared.extend(
        (BreadthFileRole.DOCUMENT, path) for path in task.source.documents
    )
    declared.append((BreadthFileRole.LICENSE, task.source.license.upstream_path))

    files: dict[tuple[str, str], BreadthFileRole] = {
        ("primary", path.relative_to(checkout).as_posix()): (
            BreadthFileRole.ROOT
            if path.relative_to(checkout).as_posix() == task.source.root
            else BreadthFileRole.DEPENDENCY
        )
        for path in closure
        if path.is_relative_to(checkout)
    }
    for path in closure:
        if not path.is_relative_to(checkout):
            source_id, relative = external_paths[path]
            files[(source_id, relative)] = BreadthFileRole.EXTERNAL_DEPENDENCY
    for role, relative in declared:
        source = _resolve_inside(checkout, relative, label="declared source")
        if not source.is_file():
            raise ValueError(f"declared source file does not exist: {relative}")
        files.setdefault(("primary", relative), role)
    for external in task.source.external_sources:
        for relative in external.modules:
            files.setdefault(
                (external.source_id, relative),
                BreadthFileRole.EXTERNAL_DEPENDENCY,
            )
        license_path = _resolve_inside(
            external_roots[external.source_id],
            external.license.upstream_path,
            label=f"external {external.source_id} license",
        )
        if not license_path.is_file():
            raise ValueError(
                f"external license does not exist: "
                f"{external.source_id}:{external.license.upstream_path}"
            )
        files[
            (external.source_id, external.license.upstream_path)
        ] = BreadthFileRole.EXTERNAL_LICENSE

    output.mkdir(parents=True)
    local_files: list[BreadthLocalFile] = []
    for (source_id, relative), role in sorted(files.items()):
        source_root = (
            checkout if source_id == "primary" else external_roots[source_id]
        )
        source = _resolve_inside(source_root, relative, label="source")
        local_relative = (
            f"upstream/{relative}"
            if source_id == "primary"
            else f"upstream/external/{source_id}/{relative}"
        )
        destination = output / local_relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        local_files.append(
            BreadthLocalFile(
                source_id=source_id,
                role=role,
                upstream_path=relative,
                local_path=local_relative,
                sha256=sha256_file(destination),
            )
        )

    imported = task.model_copy(
        update={"local_files": local_files, "status": BreadthStatus.IMPORTED}
    )
    imported_manifest = output / "breadth-task.yaml"
    imported_manifest.write_text(
        yaml.safe_dump(imported.model_dump(mode="json"), sort_keys=False),
        encoding="utf-8",
    )
    _, result = validate_breadth_task(imported_manifest)
    return imported, result
