from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from .io import load_model
from .models import TaskSpec, UpstreamFileRole, UpstreamLocalFile


_PROMPT_REQUIRED_SECTIONS = (
    "Model",
    "State",
    "Transitions",
    "Faults",
    "Fairness",
    "Properties",
    "Observable Interface",
    "Deliverables",
    "Source record",
)
_PROMPT_INTERACTION_SECTIONS = ("Communication", "Shared-memory interaction")
PROMPT_READY_STATUSES = frozenset(
    {"prompt_ready", "planned", "draft", "audited", "released"}
)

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


def validate_intake_task(
    manifest_path: Path, *, package_root: Path | None = None
) -> tuple[TaskSpec, dict[str, Any]]:
    task = load_model(manifest_path, TaskSpec)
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
            and item.role == UpstreamFileRole.DOCUMENT
            and item.upstream_path == record.path
        ]
        if len(matches) != 1:
            raise ValueError(
                "the TLC record must have exactly one imported document"
            )
        record_path = _resolve_inside(
            root, matches[0].local_path, label="TLC record"
        )
        line_count = len(record_path.read_text(encoding="utf-8").splitlines())
        if record.line_end > line_count:
            raise ValueError(
                "the TLC record line range exceeds the imported document"
            )

    # Intake packages enter the unified lifecycle at ``prompt_ready`` and use
    # the source-grounded intake prompt contract. Mature dev/private packages
    # retain their stricter task-package validation instead of being forced
    # through that historical intake template.
    prompt_required = task.curator_status == "prompt_ready"
    if prompt_required:
        prompt = _resolve_inside(root, task.prompt_path, label="prompt")
        if not prompt.is_file():
            raise ValueError(f"prompt does not exist: {task.prompt_path}")
        _validate_prompt_contract(prompt)

    return task, {
        "valid": True,
        "task_id": task.task_id,
        "curator_status": task.curator_status,
        "files_verified": len(task.local_files),
        "has_upstream_config": bool(task.source_record.configs),
        "prompt_verified": prompt_required,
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
    module_paths: dict[str, Path],
) -> str:
    """Resolve a config to an exact source module without guessing semantics.

    TLA+ repositories commonly keep ``Test1.cfg`` beside a ``Test1.tla``
    model-checking wrapper. A wrapper names the declared root, so the config
    belongs to the wrapper. A sibling that does not name the root sits below
    the root, and its config belongs to the declared root instead. No source
    content is created.
    """

    root = PurePosixPath(root_relative)
    config = PurePosixPath(config_relative)
    if root.is_absolute() or config.is_absolute():
        raise ValueError("root and config paths must be relative")
    if ".." in root.parts or ".." in config.parts:
        raise ValueError("root and config paths may not contain '..'")
    sibling = config.with_suffix(".tla").as_posix()
    path = module_paths.get(sibling)
    if path is None:
        return root.as_posix()
    try:
        references = _module_references(path.read_text(encoding="utf-8"))
    except (ValueError, OSError, UnicodeDecodeError):
        return root.as_posix()
    return sibling if root.stem in references else root.as_posix()


def stage1_input_digests(task: TaskSpec, package_root: Path) -> dict[str, str | None]:
    """Digest the package records that a bounded execution reads.

    A later change to the source record or to the observable interface makes
    an earlier bounded execution stale.
    """

    source = json.dumps(task.source_record.model_dump(mode="json"), sort_keys=True)
    interface = package_root / "interface.yaml"
    return {
        "source_record_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "interface_sha256": sha256_file(interface) if interface.is_file() else None,
    }


def import_task_source(
    manifest_path: Path,
    *,
    checkout: Path,
    output: Path,
    external_checkouts: dict[str, Path] | None = None,
) -> tuple[TaskSpec, dict[str, Any]]:
    """Copy a declared upstream artifact and dependency closure byte-for-byte."""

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
    declared: list[tuple[UpstreamFileRole, str]] = [
        (UpstreamFileRole.CONFIG, path) for path in task.source_record.configs
    ]
    declared.extend(
        (UpstreamFileRole.DOCUMENT, path) for path in task.source_record.documents
    )
    declared.append((UpstreamFileRole.LICENSE, task.source_record.license.upstream_path))

    files: dict[tuple[str, str], UpstreamFileRole] = {
        ("primary", path.relative_to(checkout).as_posix()): (
            UpstreamFileRole.ROOT
            if path.relative_to(checkout).as_posix() == task.source_record.root
            else UpstreamFileRole.DEPENDENCY
        )
        for path in closure
        if path.is_relative_to(checkout)
    }
    for path in closure:
        if not path.is_relative_to(checkout):
            source_id, relative = external_paths[path]
            files[(source_id, relative)] = UpstreamFileRole.EXTERNAL_DEPENDENCY
    for role, relative in declared:
        source = _resolve_inside(checkout, relative, label="declared source")
        if not source.is_file():
            raise ValueError(f"declared source file does not exist: {relative}")
        files.setdefault(("primary", relative), role)
    for external in task.source_record.external_sources:
        for relative in external.modules:
            files.setdefault(
                (external.source_id, relative),
                UpstreamFileRole.EXTERNAL_DEPENDENCY,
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
        ] = UpstreamFileRole.EXTERNAL_LICENSE

    output.mkdir(parents=True)
    local_files: list[UpstreamLocalFile] = []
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
            UpstreamLocalFile(
                source_id=source_id,
                role=role,
                upstream_path=relative,
                local_path=local_relative,
                sha256=sha256_file(destination),
            )
        )

    imported = task.model_copy(
        update={"local_files": local_files, "curator_status": "admitted"}
    )
    imported_manifest = output / "task.yaml"
    imported_manifest.write_text(
        yaml.safe_dump(imported.model_dump(mode="json"), sort_keys=False),
        encoding="utf-8",
    )
    _, result = validate_intake_task(imported_manifest)
    return imported, result
