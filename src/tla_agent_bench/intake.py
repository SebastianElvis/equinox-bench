from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from .io import load_model, resolve_inside, sha256_file
from .models import TaskSpec, SourceFileRole, LocalSourceFile
from .task_package import TASK_MANIFEST, package_root_from_manifest
from .tla.modules import (
    config_entry_module,
    declared_module_name,
    dependency_closure,
)


_PROMPT_REQUIRED_SECTIONS = (
    "Model",
    "State",
    "Transitions",
    "Faults",
    "Fairness",
    "Properties",
    "Observable Interface",
    "Deliverables",
)
_PROMPT_INTERACTION_SECTIONS = ("Communication", "Shared-memory interaction")
_PRIVATE_PROMPT_PATTERNS = (
    (re.compile(r"(?im)^##\s+Source record\s*$"), "a source record section"),
    (re.compile(r"(?i)\bhttps?://"), "a URL"),
    (re.compile(r"(?i)\b(?:github|gitlab|bitbucket)\.com\b"), "a repository name"),
    (re.compile(r"(?i)\bdoi:\s*\S+"), "a DOI"),
)
PROMPT_READY_STATUSES = frozenset(
    {"prompt_ready", "planned", "draft", "audited", "released"}
)


def validate_public_prompt_privacy(path: Path) -> None:
    """Reject source records and source locations in an agent-visible prompt."""

    text = path.read_text(encoding="utf-8")
    exposed = [
        label for pattern, label in _PRIVATE_PROMPT_PATTERNS if pattern.search(text)
    ]
    if exposed:
        raise ValueError(
            "invalid prompt contract: the public prompt contains "
            + ", ".join(exposed)
        )


def validate_prompt_contract(path: Path) -> None:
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
    validate_public_prompt_privacy(path)


def validate_intake_task(
    manifest_path: Path, *, package_root: Path | None = None
) -> tuple[TaskSpec, dict[str, Any]]:
    task = load_model(manifest_path, TaskSpec)
    root = package_root or package_root_from_manifest(manifest_path)

    for item in task.local_files:
        path = resolve_inside(root, item.local_path, label="local file")
        if not path.is_file():
            raise ValueError(f"local file does not exist: {item.local_path}")
        actual = sha256_file(path)
        if actual != item.sha256:
            raise ValueError(
                f"SHA-256 mismatch for {item.local_path}: "
                f"expected {item.sha256}, got {actual}"
            )

    tlc_options = task.source_record.tlc
    if (
        task.curator_status != "inventoried"
        and tlc_options is not None
        and tlc_options.record is not None
    ):
        record = tlc_options.record
        matches = [
            item
            for item in task.local_files
            if item.source_id == "primary"
            and item.role == SourceFileRole.DOCUMENT
            and item.source_path == record.path
        ]
        if len(matches) != 1:
            raise ValueError(
                "the TLC record must have exactly one imported document"
            )
        record_path = resolve_inside(
            root, matches[0].local_path, label="TLC record"
        )
        line_count = len(record_path.read_text(encoding="utf-8").splitlines())
        if record.line_end > line_count:
            raise ValueError(
                "the TLC record line range exceeds the imported document"
            )

    # Intake packages enter the unified lifecycle at ``prompt_ready`` and use
    # the based on the source intake prompt contract. Mature dev/private packages
    # retain their stricter task-package validation instead of being forced
    # through that historical intake template.
    prompt_required = task.curator_status == "prompt_ready"
    if prompt_required:
        prompt = resolve_inside(root, task.prompt_path, label="prompt")
        if not prompt.is_file():
            raise ValueError(f"prompt does not exist: {task.prompt_path}")
        validate_prompt_contract(prompt)

    return task, {
        "valid": True,
        "task_id": task.task_id,
        "curator_status": task.curator_status,
        "files_verified": len(task.local_files),
        "has_source_config": bool(task.source_record.configs),
        "prompt_verified": prompt_required,
    }




def import_task_source(
    manifest_path: Path,
    *,
    checkout: Path,
    output: Path,
    external_checkouts: dict[str, Path] | None = None,
) -> tuple[TaskSpec, dict[str, Any]]:
    """Copy a declared source module and its dependencies byte-for-byte."""

    task = load_model(manifest_path, TaskSpec)
    if task.curator_status != "inventoried":
        raise ValueError("import input must have curator_status=inventoried")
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
    if actual_commit != task.source_record.commit:
        raise ValueError(
            f"checkout commit mismatch: expected {task.source_record.commit}, got {actual_commit}"
        )

    supplied_external = external_checkouts or {}
    declared_ids = {source.source_id for source in task.source_record.external_sources}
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
    for source in task.source_record.external_sources:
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
            path = resolve_inside(
                external_root, relative, label=f"external {source.source_id}"
            )
            if not path.is_file():
                raise ValueError(
                    f"external module does not exist: {source.source_id}:{relative}"
                )
            module_name = declared_module_name(path.read_text(encoding="utf-8"))
            if module_name is None:
                raise ValueError(
                    f"external TLA+ module header not found: "
                    f"{source.source_id}:{relative}"
                )
            if module_name in external_modules:
                raise ValueError(
                    f"duplicate external module name {module_name!r}"
                )
            external_modules[module_name] = path
            external_paths[path] = (source.source_id, relative)

    source_modules = {
        path.relative_to(checkout).as_posix(): path
        for path in checkout.rglob("*.tla")
        if path.is_file()
    }
    entry_roots = {task.source_record.root}
    entry_roots.update(
        config_entry_module(task.source_record.root, config, source_modules)
        for config in task.source_record.configs
    )
    closure_set: set[Path] = set()
    for entry_root in sorted(entry_roots):
        closure_set.update(
            dependency_closure(
                checkout,
                entry_root,
                module_search_paths=task.source_record.module_search_paths,
                external_modules=external_modules,
            )
        )
    closure = sorted(closure_set)
    declared: list[tuple[SourceFileRole, str]] = [
        (SourceFileRole.CONFIG, path) for path in task.source_record.configs
    ]
    declared.extend(
        (SourceFileRole.DOCUMENT, path) for path in task.source_record.documents
    )
    declared.append((SourceFileRole.LICENSE, task.source_record.license.source_path))

    files: dict[tuple[str, str], SourceFileRole] = {
        ("primary", path.relative_to(checkout).as_posix()): (
            SourceFileRole.ROOT
            if path.relative_to(checkout).as_posix() == task.source_record.root
            else SourceFileRole.DEPENDENCY
        )
        for path in closure
        if path.is_relative_to(checkout)
    }
    for path in closure:
        if not path.is_relative_to(checkout):
            source_id, relative = external_paths[path]
            files[(source_id, relative)] = SourceFileRole.EXTERNAL_DEPENDENCY
    for role, relative in declared:
        source = resolve_inside(checkout, relative, label="declared source")
        if not source.is_file():
            raise ValueError(f"declared source file does not exist: {relative}")
        files.setdefault(("primary", relative), role)
    for external in task.source_record.external_sources:
        for relative in external.modules:
            files.setdefault(
                (external.source_id, relative),
                SourceFileRole.EXTERNAL_DEPENDENCY,
            )
        license_path = resolve_inside(
            external_roots[external.source_id],
            external.license.source_path,
            label=f"external {external.source_id} license",
        )
        if not license_path.is_file():
            raise ValueError(
                f"external license does not exist: "
                f"{external.source_id}:{external.license.source_path}"
            )
        files[
            (external.source_id, external.license.source_path)
        ] = SourceFileRole.EXTERNAL_LICENSE

    output.mkdir(parents=True)
    local_files: list[LocalSourceFile] = []
    for (source_id, relative), role in sorted(files.items()):
        source_root = (
            checkout if source_id == "primary" else external_roots[source_id]
        )
        source = resolve_inside(source_root, relative, label="source")
        local_relative = (
            f"upstream/{relative}"
            if source_id == "primary"
            else f"upstream/external/{source_id}/{relative}"
        )
        destination = output / local_relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        local_files.append(
            LocalSourceFile(
                source_id=source_id,
                role=role,
                source_path=relative,
                local_path=local_relative,
                sha256=sha256_file(destination),
            )
        )

    imported = task.model_copy(
        update={"local_files": local_files, "curator_status": "source_validated"}
    )
    imported_manifest = output / TASK_MANIFEST
    imported_manifest.parent.mkdir(parents=True, exist_ok=True)
    imported_manifest.write_text(
        yaml.safe_dump(imported.model_dump(mode="json"), sort_keys=False),
        encoding="utf-8",
    )
    _, result = validate_intake_task(imported_manifest)
    return imported, result
