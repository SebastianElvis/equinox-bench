"""Resolve TLA+ module references and dependency closures.

A TLA+ root reaches other modules through EXTENDS and INSTANCE. The importer
needs the closure to copy a complete source. The probe and the behavior
evaluator need it to resolve a candidate. The lexer strips comments and
strings first, so a module name inside a comment is not a dependency.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath

from ..io import resolve_inside, sha256_file
from ..models import TaskSpec
from ..task_package import TASK_INTERFACE

# Modules actually present in the pinned TLA+ Tools 1.7.4 JAR.  In particular,
# Functions, Json, and TLCExt are not bundled with that module and must resolve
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


_EXTENDS_RE = re.compile(r"(?m)^\s*EXTENDS\s+([^\n]+)")
_INSTANCE_RE = re.compile(r"\bINSTANCE\s+([A-Za-z][A-Za-z0-9_]*)")
_MODULE_NAME_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
_MODULE_HEADER_RE = re.compile(
    r"(?m)^\s*-{4,}\s*MODULE\s+([A-Za-z][A-Za-z0-9_]*)\s*-{4,}\s*$"
)
_MODULE_END_RE = re.compile(r"(?m)^\s*={4,}\s*$")


def declared_module_name(text: str) -> str | None:
    """Return the module name a TLA+ file declares, or None when it has none.

    The header is read after comments and strings are blanked, so a header in
    a comment does not count.
    """

    header = _MODULE_HEADER_RE.search(strip_comments_and_strings(text))
    return header.group(1) if header else None


def strip_comments_and_strings(text: str) -> str:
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


def module_references(text: str) -> set[str]:
    body = _module_body(text)
    names = set(_INSTANCE_RE.findall(body))
    names.update(_extends_names(body))
    # A TLA+ file may define nested modules and instantiate them from its outer
    # module (for example, `INSTANCE Inner`).  Those names are provided by the
    # same immutable source file, not by a separately maintained dependency.
    locally_defined = set(_MODULE_HEADER_RE.findall(body))
    return names.difference(STANDARD_MODULES).difference(locally_defined)


def extends_references(text: str) -> set[str]:
    """Return only the modules a TLA+ module extends.

    An extended module hands its declarations to the extending module. An
    instantiated module does not, because the instance substitutes them. A
    reader that needs the declarations of a module must separate the two.
    """

    body = _module_body(text)
    locally_defined = set(_MODULE_HEADER_RE.findall(body))
    return (
        _extends_names(body)
        .difference(STANDARD_MODULES)
        .difference(locally_defined)
    )


def _module_body(text: str) -> str:
    stripped = strip_comments_and_strings(text)
    header = _MODULE_HEADER_RE.search(stripped)
    if header is None:
        raise ValueError("TLA+ module header not found")
    end = _MODULE_END_RE.search(stripped, header.end())
    if end is None:
        raise ValueError("TLA+ module terminator not found")
    return stripped[header.end() : end.start()]


def _extends_names(body: str) -> set[str]:
    names: set[str] = set()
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
    return names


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
    """Return the source module and its TLA+ dependencies without rewriting files."""

    checkout = checkout.resolve()
    root = resolve_inside(checkout, root_relative, label="source root")
    search_directories = tuple(
        resolve_inside(checkout, relative, label="module search")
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
        for name in sorted(module_references(text)):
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
    """Resolve a config to an exact source module without guessing behavior.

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
        references = module_references(path.read_text(encoding="utf-8"))
    except (ValueError, OSError, UnicodeDecodeError):
        return root.as_posix()
    return sibling if root.stem in references else root.as_posix()


def stage1_input_digests(task: TaskSpec, package_root: Path) -> dict[str, str | None]:
    """Digest the package records that a bounded execution reads.

    A later change to the source record, to the observable interface, or to a
    curator model file makes an earlier bounded execution stale. A curator model
    file decides what the run executes, so it belongs here with the rest.
    """

    source = json.dumps(task.source_record.model_dump(mode="json"), sort_keys=True)
    interface = package_root / TASK_INTERFACE
    curator = json.dumps(
        [item.model_dump(mode="json") for item in task.curator_model], sort_keys=True
    )
    return {
        "source_record_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "interface_sha256": sha256_file(interface) if interface.is_file() else None,
        "curator_model_sha256": hashlib.sha256(curator.encode("utf-8")).hexdigest(),
    }
