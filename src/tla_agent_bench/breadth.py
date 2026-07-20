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

# Modules distributed with the TLA+ tools are not copied from an upstream checkout.
STANDARD_MODULES = frozenset(
    {
        "Bags",
        "FiniteSets",
        "Functions",
        "Integers",
        "Json",
        "Naturals",
        "Randomization",
        "RealTime",
        "Reals",
        "Sequences",
        "TLC",
        "TLCExt",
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


class BreadthFileRole(StrEnum):
    ROOT = "root"
    DEPENDENCY = "dependency"
    CONFIG = "config"
    DOCUMENT = "document"
    LICENSE = "license"


class BreadthLicense(StrictModel):
    identifier: str = Field(min_length=1)
    url: AnyHttpUrl
    upstream_path: str

    _validate_path = field_validator("upstream_path")(_safe_relative_path)


class BreadthSource(StrictModel):
    repository: AnyHttpUrl
    commit: str = Field(pattern=_COMMIT_PATTERN)
    root: str
    configs: list[str] = Field(default_factory=list)
    documents: list[str] = Field(min_length=1)
    module_search_paths: list[str] = Field(default_factory=list)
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
        return self


class BreadthLocalFile(StrictModel):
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
        return self


class BreadthTask(StrictModel):
    """Artifact-only intake record used to fill the broad 150-task pilot."""

    schema_version: str = Field(default="1.0", pattern=r"^1\.0$")
    task_id: str = Field(pattern=_TASK_ID_PATTERN)
    domain: Domain
    category: str = Field(min_length=1)
    source: BreadthSource
    local_files: list[BreadthLocalFile] = Field(default_factory=list)
    prompt_path: str
    status: BreadthStatus
    notes: str = ""

    _validate_prompt_path = field_validator("prompt_path")(_safe_relative_path)

    @model_validator(mode="after")
    def validate_inventory(self) -> "BreadthTask":
        upstream_paths = [item.upstream_path for item in self.local_files]
        local_paths = [item.local_path for item in self.local_files]
        if len(upstream_paths) != len(set(upstream_paths)):
            raise ValueError("local_files upstream_path values must be unique")
        if len(local_paths) != len(set(local_paths)):
            raise ValueError("local_files local_path values must be unique")

        if self.status not in {BreadthStatus.INVENTORIED, BreadthStatus.REJECTED}:
            expected = {
                self.source.root,
                *self.source.configs,
                *self.source.documents,
                self.source.license.upstream_path,
            }
            missing = sorted(expected.difference(upstream_paths))
            if missing:
                raise ValueError(
                    "imported task is missing declared upstream files: "
                    + ", ".join(missing)
                )
            roots = [
                item
                for item in self.local_files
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

    if task.status in {BreadthStatus.PROMPT_READY, BreadthStatus.EVAL_READY}:
        prompt = _resolve_inside(root, task.prompt_path, label="prompt")
        if not prompt.is_file():
            raise ValueError(f"prompt does not exist: {task.prompt_path}")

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
    text = _strip_tla_comments_and_strings(text)
    names = set(_INSTANCE_RE.findall(text))
    for match in _EXTENDS_RE.finditer(text):
        names.update(_MODULE_NAME_RE.findall(match.group(1)))
    return names.difference(STANDARD_MODULES)


def _find_module(
    checkout: Path,
    importer: Path,
    name: str,
    module_search_paths: tuple[Path, ...],
) -> Path:
    sibling = importer.parent / f"{name}.tla"
    if sibling.is_file():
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
    visited: set[Path] = set()
    while pending:
        module = pending.pop()
        if module in visited:
            continue
        visited.add(module)
        text = module.read_text(encoding="utf-8")
        for name in sorted(_module_references(text)):
            dependency = _find_module(
                checkout, module, name, search_directories
            ).resolve()
            try:
                dependency.relative_to(checkout)
            except ValueError as exc:
                raise ValueError(f"dependency escapes checkout: {dependency}") from exc
            if dependency not in visited:
                pending.append(dependency)
    return sorted(visited)


def import_breadth_task(
    manifest_path: Path,
    *,
    checkout: Path,
    output: Path,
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

    closure = dependency_closure(
        checkout,
        task.source.root,
        module_search_paths=task.source.module_search_paths,
    )
    declared: list[tuple[BreadthFileRole, str]] = [
        (BreadthFileRole.CONFIG, path) for path in task.source.configs
    ]
    declared.extend(
        (BreadthFileRole.DOCUMENT, path) for path in task.source.documents
    )
    declared.append((BreadthFileRole.LICENSE, task.source.license.upstream_path))

    files: dict[str, BreadthFileRole] = {
        path.relative_to(checkout).as_posix(): (
            BreadthFileRole.ROOT
            if path.relative_to(checkout).as_posix() == task.source.root
            else BreadthFileRole.DEPENDENCY
        )
        for path in closure
    }
    for role, relative in declared:
        source = _resolve_inside(checkout, relative, label="declared source")
        if not source.is_file():
            raise ValueError(f"declared source file does not exist: {relative}")
        files.setdefault(relative, role)

    output.mkdir(parents=True)
    local_files: list[BreadthLocalFile] = []
    for relative, role in sorted(files.items()):
        source = _resolve_inside(checkout, relative, label="source")
        local_relative = f"upstream/{relative}"
        destination = output / local_relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        local_files.append(
            BreadthLocalFile(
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
