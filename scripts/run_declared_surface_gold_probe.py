#!/usr/bin/env python3
"""Probe exact imported TLA+ roots with temporary identity contracts.

This is deliberately a diagnostic batch tool. It never writes task contracts
or protocol logic, and it never turns a semantic result into an official task
verdict.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path
from typing import Any, Callable, Sequence

import yaml

from tla_agent_bench.host_lock import (
    DEFAULT_HOST_PROBE_LOCK,
    HOST_PROBE_LOCK_ENV,
    exclusive_host_probe_lock,
)


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "registry" / "contract-scaffolding-audit.yaml"
DEFAULT_OUTPUT = (
    ROOT
    / "registry"
    / "declared-surface-gold-probe-smallest10.json"
)
CLASSIFICATION = "high_confidence_declared_surface"
PROBE_COUNT = 10
TIMEOUT_SECONDS = 60
MAX_AUDITED_TIMEOUT_RETRY_SECONDS = 120
MODULE_HEADER = re.compile(
    rb"(?m)^(\s*-{4,}\s*MODULE\s+)([A-Za-z0-9_]+)(\s*-{4,}\s*)$"
)
OPERATOR = re.compile(
    rb"(?m)^[ \t]*(Init|Next)[ \t]*(?:\\([^\\r\\n]*\\))?[ \t]*=="
)
CONFIG_DIRECTIVE = re.compile(
    r"^(CONSTANTS?|SPECIFICATION|INIT|NEXT|INVARIANTS?|PROPERT(?:Y|IES)|"
    r"CONSTRAINTS?|ACTION_CONSTRAINTS?|VIEW|SYMMETRY|ALIAS|CHECK_DEADLOCK)\b",
    re.IGNORECASE,
)
SIMPLE_CONFIG_ASSIGNMENT = re.compile(
    r"^([A-Za-z][A-Za-z0-9_]*)\s*(=|<-)\s*(.*?)\s*$"
)
ROOT_NULLARY_OPERATOR = re.compile(
    r"^([A-Za-z][A-Za-z0-9_]*)[ \t]*=="
)
ROOT_PARAMETERIZED_OPERATOR = re.compile(
    r"^([A-Za-z][A-Za-z0-9_]*)[ \t]*\(([^)\r\n]*)\)[ \t]*=="
)
ROOT_IDENTIFIER_FORMAL = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
ROOT_INFIX_OPERATOR_FORMAL = re.compile(
    r"^_(?:\\[A-Za-z][A-Za-z0-9_]*|[!#$%&*+\-./:<=>?@^|~]+)_$"
)
MODULE_HEADER_TEXT = re.compile(
    r"^[ \t]*-{4,}[ \t]+MODULE[ \t]+"
    r"([A-Za-z0-9_]+)[ \t]+-{4,}[ \t]*$"
)
MODULE_END_TEXT = re.compile(r"^[ \t]*={4,}[ \t]*$")
WRAPPER_RESERVED_IDENTIFIERS = {
    "Source",
    "Target",
    "Spec",
    "SemanticAgreement",
    "SemanticStateConstraint",
    "allVars",
    "observableVars",
    "semanticViolation",
}
# These operators are provided by the standard modules bundled with the
# pinned TLA+ Tools runtime.  The binding adapter still requires a matching
# EXTENDS edge in the exact pinned source dependency closure before it may use
# one of these exports.
PINNED_STANDARD_MODULE_OPERATOR_EXPORTS = {
    "FiniteSets": frozenset({"Cardinality", "IsFiniteSet"}),
}
PINNED_STANDARD_OPERATOR_ARITIES = {
    ("FiniteSets", "Cardinality"): 1,
    ("FiniteSets", "IsFiniteSet"): 1,
}
NULLARY_OVERRIDE_RETRY_MODE = "audited_root_nullary_self_assignment_v1"
NULLARY_MODEL_VALUE_OVERRIDE_RETRY_MODE = (
    "audited_root_nullary_model_value_assignment_v1"
)
CONFIG_BINDING_RETRY_MODE = "audited_source_grounded_config_bindings_v1"
SANY_OPERATOR_EXPORT_MODE = "source_grounded_sany_operator_export_v1"
CONFIGURED_SPEC_ALIAS_MODE = "source_grounded_configured_spec_alias_v1"
EXPORTED_CONFIGURED_SPEC_MODE = (
    "source_grounded_transitive_configured_spec_export_v1"
)
SANY_OPERATOR_EXPORT_RANK_LIMIT = 18
SANY_OPERATOR_EXPORT_MODULE = "SemanticOperatorExportPreflight"
ALL_PARSER_SUPPORTED_SURFACES_MODE = (
    "explicit_all_parser_supported_no_contract_surfaces_v1"
)
EXPLICIT_PARSER_SUPPORTED_SURFACE_MODE = (
    "explicit_named_parser_supported_no_contract_surfaces_v1"
)
AUDITED_TIMEOUT_RETRY_MODE = (
    "frozen_sany_clean_timeout_only_max_120_seconds_v1"
)
def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def load_yaml(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected YAML mapping in {path}")
    return payload


def imported_configs(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        item
        for item in manifest.get("local_files", [])
        if item.get("role") == "config"
    ]


def verified_header_rename(
    source: bytes, expected_module: str
) -> tuple[bytes, dict[str, Any]]:
    matches = list(MODULE_HEADER.finditer(source))
    matching = [
        match
        for match in matches
        if match.group(2).decode("ascii") == expected_module
    ]
    if len(matches) != 1 or len(matching) != 1:
        raise ValueError(
            f"expected exactly one outer header for {expected_module}, "
            f"found {len(matches)} headers and {len(matching)} matches"
        )
    match = matching[0]
    candidate = source[: match.start(2)] + b"Solution" + source[match.end(2) :]
    restored = (
        candidate[: match.start(2)]
        + expected_module.encode("ascii")
        + candidate[match.start(2) + len(b"Solution") :]
    )
    if restored != source:
        raise ValueError("candidate is not a reversible module-header-only rename")
    return candidate, {
        "from": expected_module,
        "to": "Solution",
        "byte_start": match.start(2),
        "source_sha256": sha256(source),
        "candidate_sha256": sha256(candidate),
        "reversible_header_only": True,
    }


def has_init_next(source: bytes) -> bool:
    found = {match.group(1).decode("ascii") for match in OPERATOR.finditer(source)}
    return found == {"Init", "Next"}


def _imported_module_inventory(
    probe: dict[str, Any],
    *,
    root: Path = ROOT,
) -> list[dict[str, Any]]:
    """Return the manifest-attested TLA+ closure used by SANY.

    The evaluator flattens imported modules by filename.  The preflight does
    the same, rejecting collisions and any manifest/hash drift before SANY is
    allowed to resolve exported names.
    """

    manifest_path = root / probe["manifest_path"]
    manifest_bytes = manifest_path.read_bytes()
    manifest = load_yaml(manifest_path)
    package = manifest_path.parent
    inventory: list[dict[str, Any]] = []
    filenames: set[str] = set()
    module_names: set[str] = set()
    module_roles = {"root", "dependency", "external_dependency"}
    config_entry_paths = {
        Path(str(item["local_path"])).with_suffix(".tla").as_posix()
        for item in manifest.get("local_files", [])
        if item.get("role") == "config"
        and isinstance(item.get("local_path"), str)
    }
    config_local_path = probe.get("config_local_path")
    if isinstance(config_local_path, str):
        active_config_entry = Path(config_local_path).with_suffix(".tla").as_posix()
    else:
        source_path = Path(probe["source_path"])
        package_path = Path(probe["package_path"])
        try:
            active_config_entry = source_path.relative_to(package_path).as_posix()
        except ValueError as error:
            raise ValueError(
                f"{probe['task_id']}: source path is outside the task package"
            ) from error
    active_config_entry_exists = any(
        item.get("role") in module_roles
        and item.get("local_path") == active_config_entry
        for item in manifest.get("local_files", [])
    )
    source_reachable_paths: set[str] = {active_config_entry}
    if active_config_entry_exists:
        candidates: dict[str, list[dict[str, Any]]] = {}
        by_path: dict[str, dict[str, Any]] = {}
        for item in manifest.get("local_files", []):
            local_path = item.get("local_path")
            if (
                item.get("role") not in module_roles
                or not isinstance(local_path, str)
                or not local_path.endswith(".tla")
            ):
                continue
            path = package / local_path
            if not path.is_file() or path.is_symlink():
                continue
            headers = list(MODULE_HEADER.finditer(path.read_bytes()))
            if not headers:
                continue
            module_name = headers[0].group(2).decode("ascii")
            candidates.setdefault(module_name, []).append(item)
            by_path[local_path] = item
        queue = [by_path[active_config_entry]]
        seen_modules: set[str] = set()
        while queue:
            item = queue.pop(0)
            local_path = item["local_path"]
            path = package / local_path
            content = path.read_bytes()
            module_name = list(MODULE_HEADER.finditer(content))[0].group(2).decode(
                "ascii"
            )
            if module_name in seen_modules:
                continue
            seen_modules.add(module_name)
            text = _outer_module_text(content.decode("utf-8"))
            references = {
                edge["module"] for edge in _module_export_edges(text)
            }
            references.update(
                re.findall(
                    r"\bINSTANCE\s+([A-Za-z][A-Za-z0-9_]*)\b",
                    _strip_tla_comments_and_strings(text),
                )
            )
            for dependency in sorted(references):
                matches = candidates.get(dependency, [])
                if len(matches) > 1:
                    raise ValueError(
                        f"{probe['task_id']}: ambiguous reachable module: "
                        f"{dependency}"
                    )
                if matches:
                    source_reachable_paths.add(matches[0]["local_path"])
                    queue.append(matches[0])
    for item in manifest.get("local_files", []):
        if item.get("role") not in module_roles or not str(
            item.get("local_path", "")
        ).endswith(".tla"):
            continue
        local_path = item.get("local_path")
        expected_hash = item.get("sha256")
        if not isinstance(local_path, str) or not isinstance(expected_hash, str):
            raise ValueError(
                f"{probe['task_id']}: imported spec lacks path/hash evidence"
            )
        if (
            active_config_entry_exists
            and local_path in config_entry_paths
            and local_path not in source_reachable_paths
        ):
            continue
        path = package / local_path
        if path.is_symlink() or not path.is_file():
            raise ValueError(
                f"{probe['task_id']}: imported spec must be a regular file: "
                f"{local_path}"
            )
        content = path.read_bytes()
        if sha256(content) != expected_hash:
            raise ValueError(
                f"{probe['task_id']}: imported spec hash drift: {local_path}"
            )
        headers = list(MODULE_HEADER.finditer(content))
        if not headers:
            raise ValueError(
                f"{probe['task_id']}: imported spec must have an outer "
                f"module header: {local_path}"
            )
        module_name = headers[0].group(2).decode("ascii")
        filename = path.name
        if filename != f"{module_name}.tla":
            raise ValueError(
                f"{probe['task_id']}: module/file mismatch in {local_path}"
            )
        if filename in filenames or module_name in module_names:
            raise ValueError(
                f"{probe['task_id']}: ambiguous flattened module: {module_name}"
            )
        filenames.add(filename)
        module_names.add(module_name)
        inventory.append(
            {
                "module": module_name,
                "local_path": (package / local_path).relative_to(root).as_posix(),
                "sha256": expected_hash,
                "bytes": len(content),
            }
        )
    inventory.sort(key=lambda item: (item["module"], item["local_path"]))
    if probe["module_name"] not in module_names:
        raise ValueError(
            f"{probe['task_id']}: root module is absent from imported closure"
        )
    probe_manifest_hash = probe.get("manifest_sha256")
    actual_manifest_hash = sha256(manifest_bytes)
    if (
        probe_manifest_hash is not None
        and probe_manifest_hash != actual_manifest_hash
    ):
        raise ValueError(f"{probe['task_id']}: manifest hash drift")
    return inventory


def _module_export_edges(source_text: str) -> list[dict[str, str]]:
    """Return conservative public-import edges from one outer module.

    ``EXTENDS`` declarations may continue on indented lines.  An unnamed
    top-level ``INSTANCE`` is also a public import, but substitutions are
    deliberately unsupported because they can rename or eliminate state.
    Named instances are not public imports and are ignored.
    """

    stripped = _strip_tla_comments_and_strings(source_text)
    lines = stripped.splitlines()
    edges: list[dict[str, str]] = []
    depth = 0
    index = 0
    while index < len(lines):
        line = lines[index]
        if MODULE_HEADER_TEXT.fullmatch(line):
            depth += 1
            index += 1
            continue
        if MODULE_END_TEXT.fullmatch(line):
            depth -= 1
            if depth == 0:
                break
            index += 1
            continue
        if depth != 1:
            index += 1
            continue
        extends = re.match(r"^EXTENDS(?:\s+(.*))?$", line)
        if extends is not None:
            pieces = [extends.group(1) or ""]
            index += 1
            while index < len(lines) and (
                not lines[index].strip() or lines[index][:1].isspace()
            ):
                pieces.append(lines[index].strip())
                index += 1
            names = [
                name.strip()
                for name in " ".join(pieces).split(",")
                if name.strip()
            ]
            if any(
                re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name) is None
                for name in names
            ):
                raise ValueError("unsupported EXTENDS declaration")
            edges.extend({"kind": "EXTENDS", "module": name} for name in names)
            continue
        instance = re.match(
            r"^INSTANCE\s+([A-Za-z][A-Za-z0-9_]*)(?:\s+(.*))?$", line
        )
        if instance is not None:
            suffix = (instance.group(2) or "").strip()
            if suffix:
                raise ValueError(
                    "unnamed INSTANCE substitutions are unsupported for "
                    "exported-state auditing"
                )
            edges.append({"kind": "INSTANCE", "module": instance.group(1)})
        index += 1
    if depth != 0:
        raise ValueError("source module nesting is unbalanced")
    return edges


def infer_exported_state_variables(
    probe: dict[str, Any],
    *,
    root: Path = ROOT,
    inventory: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Audit the complete state vector publicly exported by a root module.

    Every retained variable has an immutable declaration path/hash/line and
    a deterministic public-import path from the selected root. Same-module
    duplicate declarations emitted by PlusCal are one state symbol and retain
    duplicate-line evidence. Names exported from multiple modules remain
    ambiguous and fail closed.
    """

    closure = inventory or _imported_module_inventory(probe, root=root)
    modules: dict[str, dict[str, Any]] = {}
    for item in closure:
        content = (root / item["local_path"]).read_bytes()
        if sha256(content) != item["sha256"]:
            raise ValueError(f"{probe['task_id']}: module closure hash drift")
        modules[item["module"]] = {
            **item,
            "text": content.decode("utf-8"),
        }
    root_module = probe["module_name"]
    if root_module not in modules:
        raise ValueError(f"{probe['task_id']}: root absent from module closure")

    paths: dict[str, list[dict[str, str]]] = {root_module: []}
    queue = [root_module]
    while queue:
        module = queue.pop(0)
        for edge in _module_export_edges(modules[module]["text"]):
            # INSTANCE imports operator definitions, but its module variables
            # are parameters to those definitions rather than declarations in
            # the instantiating module's state vector.
            if edge["kind"] != "EXTENDS":
                continue
            dependency = edge["module"]
            if dependency not in modules:  # standard library or built-in module
                continue
            candidate_path = [
                *paths[module],
                {"from": module, "kind": edge["kind"], "to": dependency},
            ]
            if dependency not in paths:
                paths[dependency] = candidate_path
                queue.append(dependency)

    declarations: dict[str, list[dict[str, Any]]] = {}
    ordered_evidence: list[dict[str, Any]] = []
    for module in paths:
        item = modules[module]
        outer_text = _outer_module_text(item["text"])
        for name, declaration in _root_variable_declarations(outer_text).items():
            declaration_evidence = {
                "name": name,
                "declaration_module": module,
                "declaration_path": item["local_path"],
                "declaration_sha256": item["sha256"],
                "declaration_line": declaration["line"],
                "declaration_text": declaration["text"],
                "export_path": paths[module],
            }
            if "duplicate_lines" in declaration:
                declaration_evidence["duplicate_declaration_lines"] = declaration[
                    "duplicate_lines"
                ]
            declarations.setdefault(name, []).append(declaration_evidence)
            ordered_evidence.append(declaration_evidence)
    ambiguous = sorted(
        name for name, found in declarations.items() if len(found) != 1
    )
    if ambiguous:
        raise ValueError(
            f"{probe['task_id']}: ambiguous exported variable declarations: "
            + ", ".join(ambiguous)
        )
    return {
        "mode": "source_dependency_closure_exported_state_v1",
        "names": [item["name"] for item in ordered_evidence],
        "declarations": ordered_evidence,
    }


def _reachable_extends_inventory(
    probe: dict[str, Any],
    *,
    root: Path = ROOT,
) -> list[dict[str, Any]]:
    """Return only manifest modules in the root's public EXTENDS closure."""

    if "manifest_path" in probe:
        inventory = _imported_module_inventory(probe, root=root)
    else:
        package = root / probe["package_path"]
        inventory = []
        for path in sorted(package.rglob("*.tla")):
            content = path.read_bytes()
            headers = list(MODULE_HEADER.finditer(content))
            if not headers:
                continue
            inventory.append(
                {
                    "module": headers[0].group(2).decode("ascii"),
                    "local_path": path.relative_to(root).as_posix(),
                    "sha256": sha256(content),
                    "bytes": len(content),
                }
            )
    modules = {item["module"]: item for item in inventory}
    reachable = [probe["module_name"]]
    seen = set(reachable)
    for module in reachable:
        text = (root / modules[module]["local_path"]).read_text(encoding="utf-8")
        for edge in _module_export_edges(text):
            dependency = edge["module"]
            if (
                edge["kind"] == "EXTENDS"
                and dependency in modules
                and dependency not in seen
            ):
                seen.add(dependency)
                reachable.append(dependency)
    return [modules[module] for module in reachable]


def _reachable_dependency_inventory(
    probe: dict[str, Any],
    *,
    root: Path = ROOT,
) -> list[dict[str, Any]]:
    """Return pinned modules reached by EXTENDS or a plain INSTANCE."""

    inventory = _imported_module_inventory(probe, root=root)
    modules = {item["module"]: item for item in inventory}
    root_module = probe["module_name"]
    paths: dict[str, list[dict[str, str]]] = {root_module: []}
    queue = [root_module]
    while queue:
        module = queue.pop(0)
        text = _outer_module_text(
            (root / modules[module]["local_path"]).read_text(encoding="utf-8")
        )
        edges = list(_module_export_edges(text))
        stripped = _strip_tla_comments_and_strings(text)
        for line in stripped.splitlines():
            match = re.fullmatch(
                r"([A-Za-z][A-Za-z0-9_]*)\s*==\s*INSTANCE\s+"
                r"([A-Za-z][A-Za-z0-9_]*)\s*",
                line,
            )
            if match is not None:
                edges.append(
                    {
                        "kind": "NAMED_INSTANCE",
                        "module": match.group(2),
                    }
                )
        for edge in edges:
            dependency = edge["module"]
            if dependency not in modules or dependency in paths:
                continue
            paths[dependency] = [
                *paths[module],
                {"from": module, "kind": edge["kind"], "to": dependency},
            ]
            queue.append(dependency)
    return [
        {**modules[module], "dependency_path": paths[module]}
        for module in paths
    ]


def _outer_module_text(source_text: str) -> str:
    """Trim archival prose after the balanced outer module end."""

    lines: list[str] = []
    depth = 0
    saw_header = False
    for line in source_text.splitlines():
        lines.append(line)
        if MODULE_HEADER_TEXT.fullmatch(line):
            depth += 1
            saw_header = True
        elif MODULE_END_TEXT.fullmatch(line):
            if depth < 1:
                raise ValueError("source module nesting is unbalanced")
            depth -= 1
            if depth == 0:
                break
    if not saw_header or depth != 0:
        raise ValueError("source module nesting is unbalanced")
    return "\n".join(lines) + "\n"


def _configured_init_next_exports(
    probe: dict[str, Any], *, root: Path = ROOT
) -> tuple[str, str, dict[str, Any]] | None:
    """Read exact nullary INIT/NEXT names from an imported TLC configuration."""

    config_relative = probe.get("config_local_path")
    config_hash = probe.get("config_sha256")
    if config_relative is None and config_hash is None:
        return None
    if not isinstance(config_relative, str) or not isinstance(config_hash, str):
        raise ValueError("configured operator export requires config path and hash")
    config_path = root / probe["package_path"] / config_relative
    content = config_path.read_bytes()
    if sha256(content) != config_hash:
        raise ValueError(f"{probe['task_id']}: config hash drift")
    matches: dict[str, list[dict[str, Any]]] = {"INIT": [], "NEXT": []}
    pattern = re.compile(
        r"^(INIT|NEXT)\s+([A-Za-z][A-Za-z0-9_]*)\s*$",
        re.IGNORECASE,
    )
    for line_number, raw_line in enumerate(
        content.decode("utf-8").splitlines(), start=1
    ):
        text = raw_line.split("\\*", 1)[0].strip()
        if not text or not re.match(r"^(INIT|NEXT)\b", text, re.IGNORECASE):
            continue
        match = pattern.fullmatch(text)
        if match is None:
            raise ValueError(
                f"{probe['task_id']}: ambiguous configured INIT/NEXT directive"
            )
        directive = match.group(1).upper()
        matches[directive].append(
            {
                "directive": directive,
                "operator": match.group(2),
                "line": line_number,
                "text": text,
            }
        )
    if not matches["INIT"] and not matches["NEXT"]:
        return None
    if len(matches["INIT"]) != 1 or len(matches["NEXT"]) != 1:
        raise ValueError(
            f"{probe['task_id']}: config must contain exactly one INIT and NEXT"
        )
    init = matches["INIT"][0]["operator"]
    next_ = matches["NEXT"][0]["operator"]
    return init, next_, {
        "mode": "exact_imported_config_init_next_v1",
        "local_path": config_relative,
        "sha256": config_hash,
        "directives": {
            "init": matches["INIT"][0],
            "next": matches["NEXT"][0],
        },
    }


def _render_operator_export_preflight(
    module_name: str,
    init_operator: str = "Init",
    next_operator: str = "Next",
) -> str:
    """Render the fixed SANY-only export query for an immutable root."""

    return (
        f"---- MODULE {SANY_OPERATOR_EXPORT_MODULE} ----\n"
        f"EXTENDS {module_name}\n\n"
        f"ExportedInit == {init_operator}\n"
        f"ExportedNext == {next_operator}\n"
        "====\n"
    )


def infer_sany_exported_init_next(
    probe: dict[str, Any],
    *,
    root: Path = ROOT,
    jar_path: Path | None = None,
    timeout_seconds: int = TIMEOUT_SECONDS,
    run_command: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> dict[str, Any]:
    """Ask pinned SANY whether a root exports nullary ``Init`` and ``Next``.

    This handles operators inherited through transitive ``EXTENDS`` or an
    unnamed top-level ``INSTANCE`` without textually guessing their origin.
    A named instance does not export unqualified names and therefore fails.
    """

    if timeout_seconds < 1 or timeout_seconds > TIMEOUT_SECONDS:
        raise ValueError("SANY operator-export timeout must be between 1 and 60")
    source_path = root / probe["source_path"]
    source_bytes = source_path.read_bytes()
    if sha256(source_bytes) != probe["source_sha256"]:
        raise ValueError(f"{probe['task_id']}: source hash drift")
    inventory = _imported_module_inventory(probe, root=root)
    state_variables = infer_exported_state_variables(
        probe,
        root=root,
        inventory=inventory,
    )
    jar = (jar_path or (root / "tools" / "tla2tools.jar")).resolve()
    if jar.is_symlink() or not jar.is_file():
        raise ValueError("pinned TLA+ Tools JAR is unavailable")
    jar_bytes = jar.read_bytes()
    configured = _configured_init_next_exports(probe, root=root)
    if configured is None:
        init_operator, next_operator, config_evidence = "Init", "Next", None
    else:
        init_operator, next_operator, config_evidence = configured
    wrapper = _render_operator_export_preflight(
        probe["module_name"], init_operator, next_operator
    )
    wrapper_bytes = wrapper.encode("utf-8")

    with tempfile.TemporaryDirectory(prefix="operator-export-preflight-") as raw:
        work = Path(raw)
        for item in inventory:
            source = root / item["local_path"]
            shutil.copyfile(source, work / f"{item['module']}.tla")
        wrapper_name = f"{SANY_OPERATOR_EXPORT_MODULE}.tla"
        (work / wrapper_name).write_bytes(wrapper_bytes)
        command = [
            "java",
            "-cp",
            str(jar),
            "tla2sany.SANY",
            wrapper_name,
        ]
        try:
            process = run_command(
                command,
                cwd=work,
                text=True,
                capture_output=True,
                timeout=timeout_seconds,
                check=False,
            )
            stdout = process.stdout or ""
            stderr = process.stderr or ""
            combined = stdout + "\n" + stderr
            timed_out = False
            passed = process.returncode == 0 and not any(
                marker in combined
                for marker in (
                    "Fatal errors while parsing",
                    "*** Errors:",
                    "AbortException",
                )
            )
            exit_code = process.returncode
        except subprocess.TimeoutExpired as error:
            stdout = error.stdout or ""
            stderr = error.stderr or ""
            if isinstance(stdout, bytes):
                stdout = stdout.decode("utf-8", errors="replace")
            if isinstance(stderr, bytes):
                stderr = stderr.decode("utf-8", errors="replace")
            timed_out = True
            passed = False
            exit_code = None

    manifest_path = root / probe["manifest_path"]
    evidence = {
        "mode": SANY_OPERATOR_EXPORT_MODE,
        "passed": passed,
        "root": {
            "module": probe["module_name"],
            "source_path": probe["source_path"],
            "source_sha256": probe["source_sha256"],
        },
        "manifest": {
            "path": probe["manifest_path"],
            "sha256": sha256(manifest_path.read_bytes()),
        },
        "module_closure": inventory,
        "operators": {
            "init": {
                "name": init_operator,
                "preflight_reference": init_operator,
                "export_alias": "ExportedInit",
            },
            "next": {
                "name": next_operator,
                "preflight_reference": next_operator,
                "export_alias": "ExportedNext",
            },
        },
        "state_variables": state_variables,
        "preflight_module": {
            "module": SANY_OPERATOR_EXPORT_MODULE,
            "sha256": sha256(wrapper_bytes),
        },
        "configuration": config_evidence,
        "toolchain": {
            "jar_sha256": sha256(jar_bytes),
            "sany_class": "tla2sany.SANY",
        },
        "result": {
            "exit_code": exit_code,
            "timed_out": timed_out,
            "stdout_sha256": sha256(stdout.encode("utf-8")),
            "stderr_sha256": sha256(stderr.encode("utf-8")),
        },
    }
    if not passed:
        raise ValueError(
            f"{probe['task_id']}: SANY did not verify exported Init/Next "
            f"(exit={exit_code}, timed_out={timed_out})"
        )
    return evidence


def select_probes(
    *,
    root: Path = ROOT,
    audit_path: Path = AUDIT,
    count: int = PROBE_COUNT,
    exclude_task_ids: set[str] | None = None,
    sany_operator_export_preflight: bool = False,
    all_parser_supported_surfaces: bool = False,
    configured_spec_alias_preflight: bool = False,
    include_task_ids: set[str] | None = None,
    operator_export_rank_limit: int = SANY_OPERATOR_EXPORT_RANK_LIMIT,
    jar_path: Path | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return the smallest eligible roots and explicit excluded records."""

    if operator_export_rank_limit < 1:
        raise ValueError("operator-export rank limit must be positive")
    if all_parser_supported_surfaces and not sany_operator_export_preflight:
        raise ValueError(
            "all parser-supported surfaces require SANY operator-export preflight"
        )
    audit = load_yaml(audit_path)
    excluded_ids = exclude_task_ids or set()
    eligible: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    candidates = [
        record
        for record in audit["tasks"]
        if include_task_ids is None or record["task_id"] in include_task_ids
        if not record["semantic_contract_evidence"]["present"]
        and (
            (
                all_parser_supported_surfaces
                and record.get("parser", {}).get("supported") is True
            )
            or (
                include_task_ids is not None
                and record.get("parser", {}).get("supported") is True
            )
            or (
                not all_parser_supported_surfaces
                and record["classification"] == CLASSIFICATION
            )
        )
    ]
    candidates.sort(
        key=lambda record: (
            (root / record["root"]["local_path"]).stat().st_size,
            record["task_id"],
        )
    )
    for raw_rank, record in enumerate(candidates, start=1):
        task_id = record["task_id"]
        source_path = root / record["root"]["local_path"]
        manifest_path = root / record["manifest_path"]
        package_path = manifest_path.parent
        source = source_path.read_bytes()
        manifest = load_yaml(manifest_path)
        configs = imported_configs(manifest)
        reason: str | None = None
        if task_id in excluded_ids:
            reason = "excluded_by_report"
        elif (package_path / "semantic-contract.yaml").exists():
            reason = "working_tree_semantic_contract_present"
        elif sha256(source) != record["root"]["sha256"]:
            reason = "source_hash_mismatch"
        elif not configs:
            reason = "no_imported_config"
        operator_evidence: dict[str, Any] | None = None
        if (
            reason is None
            and has_init_next(source)
            and not configured_spec_alias_preflight
            and not all_parser_supported_surfaces
        ):
            operator_evidence = {
                "mode": "textual_root_definitions_v1",
                "root": {
                    "module": record["root"]["module_name"],
                    "source_path": record["root"]["local_path"],
                    "source_sha256": record["root"]["sha256"],
                },
                "operators": {"init": "Init", "next": "Next"},
            }
        elif reason is None and configured_spec_alias_preflight and configs:
            config = configs[0]
            preliminary = {
                "task_id": task_id,
                "manifest_path": record["manifest_path"],
                "package_path": str(Path(record["manifest_path"]).parent),
                "source_path": record["root"]["local_path"],
                "source_sha256": record["root"]["sha256"],
                "module_name": record["root"]["module_name"],
                "constants": record["declared_surface"]["constants"],
                "variables": record["declared_surface"]["variables"],
                "config_local_path": config["local_path"],
                "config_sha256": config["sha256"],
            }
            try:
                infer_audited_configured_spec_aliases(preliminary, root=root)
            except ValueError:
                reason = "configured_spec_alias_not_verified"
        elif (
            reason is None
            and sany_operator_export_preflight
            and raw_rank <= operator_export_rank_limit
        ):
            config = configs[0]
            preliminary = {
                "task_id": task_id,
                "manifest_path": record["manifest_path"],
                "package_path": str(Path(record["manifest_path"]).parent),
                "source_path": record["root"]["local_path"],
                "source_sha256": record["root"]["sha256"],
                "module_name": record["root"]["module_name"],
                "config_local_path": config["local_path"],
                "config_sha256": config["sha256"],
            }
            try:
                operator_evidence = infer_sany_exported_init_next(
                    preliminary,
                    root=root,
                    jar_path=jar_path,
                )
            except ValueError:
                reason = "sany_init_next_export_not_verified"
        elif reason is None:
            reason = "init_next_not_verified"
        if reason is None:
            try:
                verified_header_rename(source, record["root"]["module_name"])
            except ValueError:
                reason = "header_rename_not_verified"
        if reason is not None:
            excluded.append(
                {
                    "task_id": task_id,
                    "source_bytes": len(source),
                    "reason": reason,
                    "operator_export_candidate_rank": raw_rank,
                }
            )
            continue
        config = configs[0]
        selected = {
            "task_id": task_id,
            "domain": record["domain"],
            "manifest_path": record["manifest_path"],
            "package_path": str(Path(record["manifest_path"]).parent),
            "source_path": record["root"]["local_path"],
            "source_bytes": len(source),
            "source_sha256": record["root"]["sha256"],
            "module_name": record["root"]["module_name"],
            "constants": record["declared_surface"]["constants"],
            "variables": (
                operator_evidence.get("state_variables", {}).get(
                    "names", record["declared_surface"]["variables"]
                )
                if operator_evidence is not None
                and operator_evidence.get("mode") == SANY_OPERATOR_EXPORT_MODE
                else record["declared_surface"]["variables"]
            ),
            "config_local_path": config["local_path"],
            "config_upstream_path": config["upstream_path"],
            "config_sha256": config["sha256"],
            "init_next_operator_evidence": operator_evidence,
            "operator_export_candidate_rank": raw_rank,
        }
        if (
            operator_evidence is not None
            and operator_evidence.get("mode") == SANY_OPERATOR_EXPORT_MODE
        ):
            init_name = operator_evidence["operators"]["init"]["name"]
            next_name = operator_evidence["operators"]["next"]["name"]
            if (init_name, next_name) != ("Init", "Next"):
                selected.update(
                    {
                        "oracle_init_operator_path": [init_name],
                        "oracle_next_operator_path": [next_name],
                        "candidate_init_operator_path": [init_name],
                        "candidate_next_operator_path": [next_name],
                    }
                )
        if all_parser_supported_surfaces or include_task_ids is not None:
            selected["surface_audit_evidence"] = {
                "mode": (
                    ALL_PARSER_SUPPORTED_SURFACES_MODE
                    if all_parser_supported_surfaces
                    else EXPLICIT_PARSER_SUPPORTED_SURFACE_MODE
                ),
                "classification": record["classification"],
                "parser": record["parser"],
                "semantic_contract_present": False,
            }
        eligible.append(selected)
    eligible.sort(key=lambda item: (item["source_bytes"], item["task_id"]))
    excluded.sort(key=lambda item: (item["source_bytes"], item["task_id"]))
    return eligible[:count], excluded


def constants_only(config_text: str) -> str:
    # Keep this import local so selection and report checks do not depend on
    # evaluator dependencies beyond the repository's normal environment.
    import sys

    sys.path.insert(0, str(ROOT / "src"))
    from tla_agent_bench.task_semantic import extract_constant_config

    return extract_constant_config(config_text)


def _strip_tla_comments_and_strings(text: str) -> str:
    """Blank comments and strings while retaining line and column positions."""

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
    if block_depth or in_string:
        raise ValueError("source has an unterminated comment or string")
    return "".join(output)


def _root_operator_definitions(source_text: str) -> dict[str, list[dict[str, Any]]]:
    """Return conservative root-module operator evidence.

    Only unindented definitions in the outer module are eligible. This
    deliberately excludes LET-local definitions and unusual formatting rather
    than guessing about their scope.
    """

    # SANY stops at the first balanced outer-module terminator.  Some old,
    # pinned upstream files retain archival text after it, including another
    # separator.  Apply the same boundary without changing any module bytes.
    source_text = _outer_module_text(source_text)
    stripped = _strip_tla_comments_and_strings(source_text)
    original_lines = source_text.splitlines()
    definitions: dict[str, list[dict[str, Any]]] = {}
    depth = 0
    for line_number, line in enumerate(stripped.splitlines(), start=1):
        if MODULE_HEADER_TEXT.fullmatch(line):
            depth += 1
            continue
        if MODULE_END_TEXT.fullmatch(line):
            depth -= 1
            continue
        if depth != 1 or line[:1].isspace():
            continue
        match = ROOT_NULLARY_OPERATOR.match(line)
        if match is not None:
            definitions.setdefault(match.group(1), []).append(
                {
                    "line": line_number,
                    "text": original_lines[line_number - 1].strip(),
                    "arity": 0,
                }
            )
            continue
        parameterized = ROOT_PARAMETERIZED_OPERATOR.match(line)
        if parameterized is not None:
            parameters = [
                item.strip() for item in parameterized.group(2).split(",")
            ]
            if not parameters or any(
                ROOT_IDENTIFIER_FORMAL.fullmatch(item) is None
                and ROOT_INFIX_OPERATOR_FORMAL.fullmatch(item) is None
                for item in parameters
            ):
                raise ValueError(
                    "unsupported parameterized root operator definition: "
                    + original_lines[line_number - 1].strip()
                )
            definitions.setdefault(parameterized.group(1), []).append(
                {
                    "line": line_number,
                    "text": original_lines[line_number - 1].strip(),
                    "arity": len(parameters),
                }
            )
    if depth != 0:
        raise ValueError("source module nesting is unbalanced")
    return definitions


def _root_nullary_operator_expressions(source_text: str) -> dict[str, str]:
    """Recover conservative exact bodies of unique outer nullary operators."""

    definitions = _root_operator_definitions(source_text)
    original = source_text.splitlines()
    expressions: dict[str, str] = {}
    for name, found in definitions.items():
        if len(found) != 1 or found[0]["arity"] != 0:
            continue
        start = found[0]["line"] - 1
        match = re.fullmatch(
            rf"{re.escape(name)}\s*==\s*(.*)", original[start].strip()
        )
        if match is None:
            raise ValueError(f"unsupported root nullary operator body: {name}")
        pieces = [match.group(1).strip()]
        index = start + 1
        if not pieces[0] and index < len(original):
            continuation = original[index].strip()
            if (
                original[index]
                and not original[index][:1].isspace()
                and _toolbox_finite_expression(continuation)
            ):
                # Toolbox model modules put generated finite values on one
                # unindented line after an empty nullary definition header.
                # Admit only the deliberately small literal grammar below;
                # definitions, LET expressions, and arbitrary TLA+ remain
                # outside this recovery path.
                pieces.append(continuation)
                index += 1
        while index < len(original):
            line = original[index]
            if not line.strip():
                break
            if not line[:1].isspace():
                break
            pieces.append(line.strip())
            index += 1
        expression = " ".join(piece for piece in pieces if piece)
        if (
            not expression
            or any(token in expression for token in ("----", "====", "(*", "\\*"))
        ):
            continue
        expressions[name] = expression
    return expressions


def _root_nullary_operator_expression_ignoring_line_comments(
    source_text: str, name: str
) -> str:
    """Recover one exact nullary body while dropping TLA+ line comments."""

    definitions = _root_operator_definitions(source_text).get(name, [])
    if len(definitions) != 1 or definitions[0]["arity"] != 0:
        raise ValueError(f"nullary operator lacks one exact definition: {name}")
    original = source_text.splitlines()
    start = definitions[0]["line"] - 1
    match = re.fullmatch(
        rf"{re.escape(name)}\s*==\s*(.*)", original[start].strip()
    )
    if match is None:
        raise ValueError(f"unsupported nullary operator body: {name}")
    pieces = [match.group(1).partition("\\*")[0].strip()]
    index = start + 1
    while index < len(original):
        line = original[index]
        if not line.strip() or not line[:1].isspace():
            break
        pieces.append(line.partition("\\*")[0].strip())
        index += 1
    expression = " ".join(piece for piece in pieces if piece)
    if not expression or any(token in expression for token in ("----", "====", "(*")):
        raise ValueError(f"unsupported nullary operator expression: {name}")
    return expression


def _root_parameterized_operator_expression(
    source_text: str,
    name: str,
    arity: int,
) -> tuple[list[str], str]:
    """Recover one exact outer parameterized operator body and formals."""

    definitions = _root_operator_definitions(source_text).get(name, [])
    if len(definitions) != 1 or definitions[0]["arity"] != arity:
        raise ValueError(
            f"parameterized operator lacks one exact arity-{arity} definition: {name}"
        )
    original = source_text.splitlines()
    start = definitions[0]["line"] - 1
    match = re.fullmatch(
        rf"{re.escape(name)}\s*\(([^)]*)\)\s*==\s*(.*)",
        original[start].strip(),
    )
    if match is None:
        raise ValueError(f"unsupported parameterized operator body: {name}")
    parameters = [item.strip() for item in match.group(1).split(",")]
    if (
        len(parameters) != arity
        or len(parameters) != len(set(parameters))
        or any(
            re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", item) is None
            for item in parameters
        )
    ):
        raise ValueError(f"unsupported parameterized operator formals: {name}")
    pieces = [match.group(2).strip()]
    index = start + 1
    while index < len(original):
        line = original[index]
        if not line.strip() or not line[:1].isspace():
            break
        pieces.append(line.strip())
        index += 1
    expression = " ".join(piece for piece in pieces if piece)
    if (
        not expression
        or any(token in expression for token in ("----", "====", "(*", "\\*"))
    ):
        raise ValueError(f"unsupported parameterized operator expression: {name}")
    return parameters, expression


def _toolbox_finite_expression(expression: str) -> bool:
    """Recognize a scalar or balanced finite set/tuple literal only."""

    if re.fullmatch(
        r'(?:[A-Za-z][A-Za-z0-9_]*|-?[0-9]+|"(?:\\.|[^"\\])*")',
        expression,
    ):
        return True
    if not (
        (expression.startswith("{") and expression.endswith("}"))
        or (expression.startswith("<<") and expression.endswith(">>"))
    ):
        return False
    token = re.compile(
        r'\s+|"(?:\\.|[^"\\])*"|[A-Za-z][A-Za-z0-9_]*|-?[0-9]+'
        r"|<<|>>|\{|\}|,"
    )
    stack: list[str] = []
    position = 0
    while position < len(expression):
        match = token.match(expression, position)
        if match is None:
            return False
        value = match.group(0)
        position = match.end()
        if value in {"{", "<<"}:
            stack.append(value)
        elif value == "}":
            if not stack or stack.pop() != "{":
                return False
        elif value == ">>":
            if not stack or stack.pop() != "<<":
                return False
    return not stack


def _bound_expression_identifiers(expression: str) -> set[str]:
    """Return names bound by a simple quantified or CHOOSE expression."""

    quantified = {
        match.group(1)
        for match in re.finditer(
            r"(?:\\E|\\A|CHOOSE)\s+([A-Za-z][A-Za-z0-9_]*)\s+\\in\b",
            expression,
        )
    }
    function_or_set = {
        match.group(1)
        for match in re.finditer(
            r"(?:\[|\{)\s*([A-Za-z][A-Za-z0-9_]*)\s+\\in\b",
            expression,
        )
    }
    set_comprehension = {
        match.group(1)
        for match in re.finditer(
            r"(?:^|:|,)\s*([A-Za-z][A-Za-z0-9_]*)\s+\\in\b",
            expression,
        )
    }
    let_bindings = {
        match.group(1)
        for match in re.finditer(
            r"\bLET\s+([A-Za-z][A-Za-z0-9_]*)\s*==",
            expression,
        )
    }
    return quantified.union(function_or_set, set_comprehension, let_bindings)


TLA_EXPRESSION_KEYWORDS = {
    "A",
    "BOOLEAN",
    "CASE",
    "CHOOSE",
    "DOMAIN",
    "E",
    "ELSE",
    "EXCEPT",
    "FALSE",
    "IF",
    "IN",
    "INSTANCE",
    "LET",
    "OTHER",
    "SUBSET",
    "THEN",
    "TRUE",
    "UNCHANGED",
    "UNION",
    "in",
}


def _instance_module_identifiers(expression: str) -> set[str]:
    """Return module names used by plain INSTANCE expressions."""

    return {
        match.group(1)
        for match in re.finditer(
            r"\bINSTANCE\s+([A-Za-z][A-Za-z0-9_]*)\b",
            _strip_tla_comments_and_strings(expression),
        )
    }


def _qualified_member_identifiers(expression: str) -> set[str]:
    """Return record fields and instance members, which are not free names."""

    return set(
        re.findall(
            r"(?:!|\.)\s*([A-Za-z][A-Za-z0-9_]*)\b",
            _strip_tla_comments_and_strings(expression),
        )
    )


def _root_operator_expression_environment(
    source_text: str,
) -> dict[str, tuple[list[str], str]]:
    """Recover exact bodies and formals for unique root operators."""

    definitions = _root_operator_definitions(source_text)
    nullary = _root_nullary_operator_expressions(source_text)
    environment: dict[str, tuple[list[str], str]] = {
        name: ([], expression) for name, expression in nullary.items()
    }
    for name, found in definitions.items():
        if len(found) != 1 or found[0]["arity"] == 0:
            continue
        try:
            parameters, expression = _root_parameterized_operator_expression(
                source_text, name, found[0]["arity"]
            )
        except ValueError:
            # Keep the environment conservative. If a selected copied
            # operator reaches this definition, the dependency audit below
            # will reject it instead of guessing its body.
            continue
        environment[name] = (parameters, expression)
    return environment


def _configured_specification_evidence(config_text: str) -> dict[str, Any]:
    """Return one exact, nonempty TLC ``SPECIFICATION`` directive."""

    matches: list[dict[str, Any]] = []
    stripped = _strip_tla_comments_and_strings(config_text)
    original = config_text.splitlines()
    stripped_lines = stripped.splitlines()
    for line_number, line in enumerate(stripped_lines, start=1):
        match = re.fullmatch(
            r"\s*SPECIFICATION\s+([A-Za-z][A-Za-z0-9_]*)\s*", line
        )
        if match is not None:
            matches.append(
                {
                    "name": match.group(1),
                    "line": line_number,
                    "text": original[line_number - 1].strip(),
                    "directive_line": line_number,
                    "name_line": line_number,
                }
            )
        elif re.fullmatch(r"\s*SPECIFICATION\s*", line):
            if line_number >= len(stripped_lines):
                raise ValueError("configured SPECIFICATION has no operator name")
            continuation = stripped_lines[line_number]
            name = re.fullmatch(
                r"\s*([A-Za-z][A-Za-z0-9_]*)\s*", continuation
            )
            if name is None:
                raise ValueError(
                    "configured SPECIFICATION continuation must name one identifier"
                )
            matches.append(
                {
                    "name": name.group(1),
                    "line": line_number,
                    "text": original[line_number - 1].strip(),
                    "directive_line": line_number,
                    "name_line": line_number + 1,
                    "name_text": original[line_number].strip(),
                }
            )
        elif re.match(r"\s*SPECIFICATION\b", line):
            raise ValueError("configured SPECIFICATION must name one identifier")
    if len(matches) != 1:
        raise ValueError("config must contain exactly one SPECIFICATION directive")
    return matches[0]


def _configured_init_next_evidence(config_text: str) -> dict[str, Any]:
    """Return one exact identifier-only ``INIT`` and ``NEXT`` pair."""

    stripped_lines = _strip_tla_comments_and_strings(config_text).splitlines()
    original_lines = config_text.splitlines()

    def one_directive(keyword: str) -> dict[str, Any]:
        matches: list[dict[str, Any]] = []
        for line_number, line in enumerate(stripped_lines, start=1):
            same_line = re.fullmatch(
                rf"\s*{keyword}\s+([A-Za-z][A-Za-z0-9_]*)\s*", line
            )
            if same_line is not None:
                matches.append(
                    {
                        "name": same_line.group(1),
                        "directive_line": line_number,
                        "name_line": line_number,
                        "text": original_lines[line_number - 1].strip(),
                    }
                )
                continue
            if re.fullmatch(rf"\s*{keyword}\s*", line):
                if line_number >= len(stripped_lines):
                    raise ValueError(f"configured {keyword} has no operator name")
                continuation = re.fullmatch(
                    r"\s*([A-Za-z][A-Za-z0-9_]*)\s*",
                    stripped_lines[line_number],
                )
                if continuation is None:
                    raise ValueError(
                        f"configured {keyword} continuation must name one identifier"
                    )
                matches.append(
                    {
                        "name": continuation.group(1),
                        "directive_line": line_number,
                        "name_line": line_number + 1,
                        "text": original_lines[line_number - 1].strip(),
                        "name_text": original_lines[line_number].strip(),
                    }
                )
            elif re.match(rf"\s*{keyword}\b", line):
                raise ValueError(f"configured {keyword} must name one identifier")
        if len(matches) != 1:
            raise ValueError(
                f"config must contain exactly one {keyword} directive"
            )
        return matches[0]

    return {"mode": "init_next", "init": one_directive("INIT"), "next": one_directive("NEXT")}


def _configured_constraint_evidence(config_text: str) -> dict[str, Any]:
    """Return exact identifier-only state and action constraint directives."""

    stripped_lines = _strip_tla_comments_and_strings(config_text).splitlines()
    original_lines = config_text.splitlines()
    collected: dict[str, list[dict[str, Any]]] = {
        "state": [],
        "action": [],
    }
    active: str | None = None
    for line_number, stripped_line in enumerate(stripped_lines, start=1):
        line = stripped_line.strip()
        directive = CONFIG_DIRECTIVE.match(line)
        tail = ""
        if directive is not None:
            keyword = directive.group(1).upper()
            if keyword in {"CONSTRAINT", "CONSTRAINTS"}:
                active = "state"
            elif keyword in {"ACTION_CONSTRAINT", "ACTION_CONSTRAINTS"}:
                active = "action"
            else:
                active = None
            tail = line[directive.end() :].strip()
        elif active is not None:
            tail = line
        if active is None or not tail:
            continue
        names = tail.split()
        if any(
            re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name) is None
            for name in names
        ):
            raise ValueError(
                f"configured {active} constraint must contain only "
                f"operator identifiers at line {line_number}"
            )
        collected[active].extend(
            {
                "name": name,
                "line": line_number,
                "text": original_lines[line_number - 1].strip(),
            }
            for name in names
        )
    for kind, entries in collected.items():
        names = [entry["name"] for entry in entries]
        if len(names) != len(set(names)):
            raise ValueError(f"configured {kind} constraints contain duplicates")
    return collected


def _root_operator_body(
    source_text: str, name: str
) -> tuple[str, dict[str, Any]]:
    """Recover one exact outer-module nullary body through its next definition."""

    definitions = _root_operator_definitions(source_text).get(name, [])
    if len(definitions) != 1 or definitions[0]["arity"] != 0:
        raise ValueError(
            "configured specification is not one root nullary operator: " + name
        )
    definition = definitions[0]
    stripped_lines = _strip_tla_comments_and_strings(source_text).splitlines()
    original_lines = source_text.splitlines()
    start = definition["line"] - 1
    first = re.fullmatch(
        rf"{re.escape(name)}\s*==\s*(.*)", stripped_lines[start].strip()
    )
    if first is None:
        raise ValueError(f"unsupported configured specification definition: {name}")
    pieces = [first.group(1)]
    index = start + 1
    while index < len(stripped_lines):
        line = stripped_lines[index]
        if MODULE_END_TEXT.fullmatch(line):
            break
        if line and not line[:1].isspace():
            if ROOT_NULLARY_OPERATOR.match(
                line
            ) or ROOT_PARAMETERIZED_OPERATOR.match(line):
                break
        pieces.append(line)
        index += 1
    body = "\n".join(pieces)
    if not body.strip():
        raise ValueError(f"configured specification has an empty body: {name}")
    return body, {
        "name": name,
        "line": definition["line"],
        "text": original_lines[start].strip(),
        "body_end_line": index,
    }


def _reachable_unqualified_export_inventory(
    probe: dict[str, Any],
    *,
    root: Path,
    inventory: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return exact public exports through EXTENDS or bare unnamed INSTANCE.

    Named instances are excluded by _module_export_edges. Unnamed instances
    with substitutions fail closed there because substitutions can alter the
    exported operator body.
    """

    modules = {item["module"]: item for item in inventory}
    root_module = probe["module_name"]
    if root_module not in modules:
        raise ValueError("root module is absent from pinned closure")
    paths: dict[str, list[dict[str, str]]] = {root_module: []}
    queue = [root_module]
    while queue:
        module = queue.pop(0)
        text = _outer_module_text(
            (root / modules[module]["local_path"]).read_text(encoding="utf-8")
        )
        for edge in _module_export_edges(text):
            dependency = edge["module"]
            if dependency not in modules:
                continue
            candidate = [
                *paths[module],
                {"from": module, "kind": edge["kind"], "to": dependency},
            ]
            if dependency not in paths:
                paths[dependency] = candidate
                queue.append(dependency)
    return [{**modules[module], "export_path": paths[module]} for module in paths]


def _exported_configured_spec_body(
    probe: dict[str, Any],
    name: str,
    *,
    root: Path,
    inventory: list[dict[str, Any]],
) -> tuple[str, dict[str, Any]]:
    """Resolve one configured spec uniquely from the public source closure."""

    candidates: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    for item in _reachable_unqualified_export_inventory(
        probe, root=root, inventory=inventory
    ):
        text = _outer_module_text(
            (root / item["local_path"]).read_text(encoding="utf-8")
        )
        definitions = _root_operator_definitions(text).get(name, [])
        for definition in definitions:
            if definition["arity"] == 0:
                candidates.append((text, item, definition))
    if len(candidates) != 1:
        raise ValueError(
            "configured specification is not one uniquely exported nullary "
            f"operator: {name}"
        )
    text, item, _ = candidates[0]
    body, definition = _root_operator_body(text, name)
    return body, {
        **definition,
        "mode": EXPORTED_CONFIGURED_SPEC_MODE,
        "resolution": "transitive_unqualified_export",
        "module": item["module"],
        "source_path": item["local_path"],
        "source_sha256": item["sha256"],
        "export_path": item["export_path"],
    }


def _decompose_spec_body(body: str) -> tuple[list[str], list[str]]:
    """Recognize only the canonical ``Init /\\ [][Next]_vars`` prefix."""

    compact = re.sub(r"\s+", " ", body).strip()
    match = re.match(
        r"^(?:/\\\s*)?"
        r"(?P<init>[A-Za-z][A-Za-z0-9_]*(?:![A-Za-z][A-Za-z0-9_]*)?)"
        r"\s*/\\\s*\[\]\[\s*"
        r"(?P<next>[A-Za-z][A-Za-z0-9_]*(?:![A-Za-z][A-Za-z0-9_]*)?)"
        r"\s*\]_",
        compact,
    )
    if match is None:
        raise ValueError(
            "configured specification must begin with canonical "
            "Init /\\ [][Next]_state decomposition"
        )
    return match.group("init").split("!"), match.group("next").split("!")


def _resolve_configured_spec_alias_chain(
    probe: dict[str, Any],
    body: str,
    definition: dict[str, Any],
    *,
    root: Path,
    inventory: list[dict[str, Any]],
) -> tuple[str, dict[str, Any]]:
    """Follow only unique unqualified nullary aliases to a specification body."""

    chain: list[dict[str, Any]] = []
    seen = {definition["name"]}
    while True:
        semantic_lines = [
            line.strip()
            for line in body.splitlines()
            if line.strip() and re.fullmatch(r"-{4,}", line.strip()) is None
        ]
        compact = re.sub(r"\s+", " ", " ".join(semantic_lines)).strip()
        alias = re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", compact)
        if alias is None:
            break
        name = alias.group(0)
        if name in seen:
            raise ValueError("configured specification alias cycle: " + name)
        seen.add(name)
        resolved_body, resolved = _exported_configured_spec_body(
            probe,
            name,
            root=root,
            inventory=inventory,
        )
        chain.append(
            {
                "from": definition["name"],
                "to": name,
                "from_line": definition["line"],
                "to_module": resolved["module"],
                "to_source_path": resolved["source_path"],
                "to_source_sha256": resolved["source_sha256"],
                "to_line": resolved["line"],
            }
        )
        body = resolved_body
        definition = resolved
    if chain:
        definition = {**definition, "configured_alias_chain": chain}
    return body, definition


def _resolve_operator_path(
    probe: dict[str, Any],
    path: list[str],
    *,
    root: Path,
    inventory: list[dict[str, Any]],
    allow_unnamed_instance_exports: bool = False,
) -> dict[str, Any]:
    """Resolve an unqualified export or one unsubstituted named INSTANCE path."""

    modules = {item["module"]: item for item in inventory}
    root_item = modules[probe["module_name"]]
    root_text = _outer_module_text(
        (root / root_item["local_path"]).read_text(encoding="utf-8")
    )
    if len(path) == 1:
        candidates: list[dict[str, Any]] = []
        reachable = (
            _reachable_unqualified_export_inventory(
                probe, root=root, inventory=inventory
            )
            if allow_unnamed_instance_exports
            else _reachable_extends_inventory(probe, root=root)
        )
        for item in reachable:
            text = _outer_module_text(
                (root / item["local_path"]).read_text(encoding="utf-8")
            )
            for definition in _root_operator_definitions(text).get(path[0], []):
                if definition["arity"] == 0:
                    candidates.append({**definition, **item})
        if len(candidates) != 1:
            raise ValueError(
                f"unqualified configured operator is not uniquely resolved: {path[0]}"
            )
        found = candidates[0]
        return {
            "path": path,
            "resolution": (
                "reachable_unqualified_export"
                if allow_unnamed_instance_exports
                else "reachable_extends_export"
            ),
            "module": found["module"],
            "source_path": found["local_path"],
            "source_sha256": found["sha256"],
            "source_line": found["line"],
            "source_text": found["text"],
            **(
                {"export_path": found["export_path"]}
                if allow_unnamed_instance_exports
                else {}
            ),
            "nullary": True,
        }
    if len(path) != 2:
        raise ValueError("configured operator path depth must be one or two")
    alias, operator = path
    stripped = _strip_tla_comments_and_strings(root_text)
    instances: list[dict[str, Any]] = []
    for line_number, line in enumerate(stripped.splitlines(), start=1):
        match = re.fullmatch(
            rf"{re.escape(alias)}\s*==\s*INSTANCE\s+"
            r"([A-Za-z][A-Za-z0-9_]*)\s*",
            line,
        )
        if match is not None:
            instances.append({"module": match.group(1), "line": line_number})
    if len(instances) != 1:
        raise ValueError(
            "qualified configured operator lacks one plain named INSTANCE: "
            + alias
        )
    instance = instances[0]
    target = modules.get(instance["module"])
    if target is None:
        raise ValueError(
            "qualified INSTANCE module is absent from pinned closure: "
            + instance["module"]
        )
    target_text = _outer_module_text(
        (root / target["local_path"]).read_text(encoding="utf-8")
    )
    definitions = _root_operator_definitions(target_text).get(operator, [])
    if len(definitions) != 1 or definitions[0]["arity"] != 0:
        raise ValueError(
            "qualified configured operator is not one target nullary definition: "
            + operator
        )
    definition = definitions[0]
    return {
        "path": path,
        "resolution": "plain_named_instance",
        "instance": {
            "alias": alias,
            "module": instance["module"],
            "source_path": root_item["local_path"],
            "source_sha256": root_item["sha256"],
            "source_line": instance["line"],
            "source_text": root_text.splitlines()[instance["line"] - 1].strip(),
            "no_substitutions": True,
        },
        "module": target["module"],
        "source_path": target["local_path"],
        "source_sha256": target["sha256"],
        "source_line": definition["line"],
        "source_text": definition["text"],
        "nullary": True,
    }


def infer_audited_configured_spec_aliases(
    probe: dict[str, Any],
    *,
    root: Path = ROOT,
    include_configured_semantics: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Recover Init/Next paths from one pinned configured specification."""

    source_path = root / probe["source_path"]
    config_path = root / probe["package_path"] / probe["config_local_path"]
    source_bytes = source_path.read_bytes()
    config_bytes = config_path.read_bytes()
    if sha256(source_bytes) != probe["source_sha256"]:
        raise ValueError(f"{probe['task_id']}: source hash drift")
    if sha256(config_bytes) != probe["config_sha256"]:
        raise ValueError(f"{probe['task_id']}: config hash drift")
    config_text = config_bytes.decode("utf-8")
    configured_mode = "specification"
    try:
        configured = _configured_specification_evidence(config_text)
    except ValueError as error:
        if str(error) != "config must contain exactly one SPECIFICATION directive":
            raise
        configured = _configured_init_next_evidence(config_text)
        configured_mode = "init_next"
    inventory = _imported_module_inventory(probe, root=root)
    if configured_mode == "specification":
        try:
            body, definition = _root_operator_body(
                _outer_module_text(source_bytes.decode("utf-8")), configured["name"]
            )
        except ValueError as error:
            if "not one root nullary operator" not in str(error):
                raise
            body, definition = _exported_configured_spec_body(
                probe,
                configured["name"],
                root=root,
                inventory=inventory,
            )
        body, definition = _resolve_configured_spec_alias_chain(
            probe,
            body,
            definition,
            root=root,
            inventory=inventory,
        )
        init_path, next_path = _decompose_spec_body(body)
        exported_definition = definition.get("mode") == EXPORTED_CONFIGURED_SPEC_MODE
    else:
        init_path = [configured["init"]["name"]]
        next_path = [configured["next"]["name"]]
        definition = {
            "mode": "configured_init_next_directives",
            "init": configured["init"],
            "next": configured["next"],
        }
        # TLC resolves INIT/NEXT names through the imported module closure.
        # Let the audited resolver do the same, while still requiring one exact
        # pinned declaration for each path.
        exported_definition = True
    assignments = _constant_assignment_evidence(config_text)
    behavior_substitutions: dict[str, str] = {}
    substitution_evidence: list[dict[str, Any]] = []

    def configured_behavior_path(
        role: str, path: list[str]
    ) -> tuple[list[str], dict[str, Any]]:
        original_resolution = _resolve_operator_path(
            probe,
            path,
            root=root,
            inventory=inventory,
            allow_unnamed_instance_exports=exported_definition,
        )
        if not include_configured_semantics or len(path) != 1:
            return path, original_resolution
        matches = [
            item
            for item in assignments
            if item["name"] == path[0] and item["operator"] == "<-"
        ]
        if not matches:
            return path, original_resolution
        if len(matches) != 1:
            raise ValueError(
                f"{probe['task_id']}: configured {role} operator has "
                "ambiguous config substitutions"
            )
        assignment = matches[0]
        target = assignment["value"]
        if target == path[0]:
            raise ValueError(
                f"{probe['task_id']}: configured {role} operator has a "
                "self substitution"
            )
        effective_path = [target]
        effective_resolution = _resolve_operator_path(
            probe,
            effective_path,
            root=root,
            inventory=inventory,
            allow_unnamed_instance_exports=exported_definition,
        )
        if path[0] in behavior_substitutions:
            raise ValueError(
                f"{probe['task_id']}: one configured behavior operator is "
                "used for both Init and Next"
            )
        behavior_substitutions[path[0]] = target
        substitution_evidence.append(
            {
                "role": role,
                "name": path[0],
                "assigned_operator": target,
                "config_line": assignment["line"],
                "config_text": assignment["text"],
                "original_resolution": original_resolution,
                "effective_resolution": effective_resolution,
                "simple_unqualified_paths": True,
            }
        )
        return effective_path, effective_resolution

    init_path, init_resolution = configured_behavior_path("init", init_path)
    next_path, next_resolution = configured_behavior_path("next", next_path)
    configured_constraints = (
        _configured_constraint_evidence(config_text)
        if include_configured_semantics
        else {"state": [], "action": []}
    )
    resolved_constraints: dict[str, list[dict[str, Any]]] = {
        "state": [],
        "action": [],
    }
    for kind, entries in configured_constraints.items():
        for entry in entries:
            resolution = _resolve_operator_path(
                probe,
                [entry["name"]],
                root=root,
                inventory=inventory,
                allow_unnamed_instance_exports=True,
            )
            resolved_constraints[kind].append(
                {**entry, "resolution": resolution}
            )
    aliases = {
        "oracle_init_operator_path": init_path,
        "oracle_next_operator_path": next_path,
    }
    if behavior_substitutions:
        aliases["configured_behavior_substitutions"] = behavior_substitutions
    if configured_constraints["state"]:
        aliases["oracle_state_constraints"] = [
            item["name"] for item in configured_constraints["state"]
        ]
    if configured_constraints["action"]:
        aliases["oracle_action_constraints"] = [
            item["name"] for item in configured_constraints["action"]
        ]
    return aliases, {
        "mode": CONFIGURED_SPEC_ALIAS_MODE,
        "root": {
            "module": probe["module_name"],
            "source_path": probe["source_path"],
            "source_sha256": probe["source_sha256"],
        },
        "config": {
            "local_path": probe["config_local_path"],
            "sha256": probe["config_sha256"],
            **(
                {"specification": configured}
                if configured_mode == "specification"
                else {
                    "behavior_mode": configured_mode,
                    "init": configured["init"],
                    "next": configured["next"],
                }
            ),
        },
        "specification_definition": definition,
        "operators": {"init": init_resolution, "next": next_resolution},
        **(
            {"behavior_substitutions": substitution_evidence}
            if substitution_evidence
            else {}
        ),
        **(
            {"constraints": resolved_constraints}
            if any(resolved_constraints.values())
            else {}
        ),
        "module_closure": inventory,
    }


def _constant_declaration_signatures(
    declaration_text: str,
) -> list[tuple[str, int]]:
    """Parse a TLA+ constant declaration without guessing operator arities."""

    signatures: list[tuple[str, int]] = []
    position = 0
    declaration = re.compile(
        r"([A-Za-z][A-Za-z0-9_]*)"
        r"(?:\(\s*(_(?:\s*,\s*_)*)\s*\))?"
    )
    whitespace = re.compile(r"\s*")
    while position < len(declaration_text):
        position = whitespace.match(declaration_text, position).end()
        if position == len(declaration_text):
            break
        match = declaration.match(declaration_text, position)
        if match is None:
            excerpt = declaration_text[position : position + 40].strip()
            raise ValueError(
                "unsupported constant declaration syntax near: " + excerpt
            )
        placeholders = match.group(2)
        arity = 0 if placeholders is None else placeholders.count("_")
        signatures.append((match.group(1), arity))
        position = whitespace.match(declaration_text, match.end()).end()
        if position == len(declaration_text):
            break
        if declaration_text[position] != ",":
            excerpt = declaration_text[position : position + 40].strip()
            raise ValueError(
                "unsupported constant declaration syntax near: " + excerpt
            )
        position += 1
        if whitespace.match(declaration_text, position).end() == len(
            declaration_text
        ):
            raise ValueError("constant declaration has a trailing comma")
    if not signatures:
        raise ValueError("empty constant declaration")
    return signatures


def _root_constant_declarations(source_text: str) -> dict[str, dict[str, Any]]:
    """Return conservative outer-module constant declaration evidence."""

    source_text = _outer_module_text(source_text)
    stripped = _strip_tla_comments_and_strings(source_text)
    original = source_text.splitlines()
    lines = stripped.splitlines()
    declarations: dict[str, dict[str, Any]] = {}
    depth = 0
    index = 0
    while index < len(lines):
        line = lines[index]
        if MODULE_HEADER_TEXT.fullmatch(line):
            depth += 1
            index += 1
            continue
        if MODULE_END_TEXT.fullmatch(line):
            depth -= 1
            index += 1
            continue
        match = re.match(r"^CONSTANTS?\b(.*)$", line) if depth == 1 else None
        if match is None:
            index += 1
            continue
        pieces = [match.group(1)]
        start = index + 1
        index += 1
        if not match.group(1).strip():
            while index < len(lines) and not lines[index].strip():
                pieces.append(lines[index])
                index += 1
            if index < len(lines) and not lines[index][:1].isspace():
                # Toolbox-generated model modules put CONSTANTS on a line by
                # itself and the declaration list on the following,
                # unindented line.  Accept that line only when the existing
                # conservative parser can account for every character in it.
                # In particular, do not use the line shape to infer names.
                _constant_declaration_signatures(lines[index])
                pieces.append(lines[index])
                index += 1
        while index < len(lines) and (
            not lines[index].strip() or lines[index][:1].isspace()
        ):
            pieces.append(lines[index])
            index += 1
        declaration_text = "\n".join(pieces)
        signatures = _constant_declaration_signatures(declaration_text)
        for name, arity in signatures:
            if name in declarations:
                raise ValueError(f"duplicate root constant declaration: {name}")
            declarations[name] = {
                "line": start,
                "text": original[start - 1].strip(),
                "arity": arity,
            }
    if depth != 0:
        raise ValueError("source module nesting is unbalanced")
    return declarations


def _root_variable_declarations(source_text: str) -> dict[str, dict[str, Any]]:
    """Return conservative outer-module variable declaration evidence."""

    source_text = _outer_module_text(source_text)
    stripped = _strip_tla_comments_and_strings(source_text)
    original = source_text.splitlines()
    lines = stripped.splitlines()
    declarations: dict[str, dict[str, Any]] = {}
    depth = 0
    index = 0
    while index < len(lines):
        line = lines[index]
        if MODULE_HEADER_TEXT.fullmatch(line):
            depth += 1
            index += 1
            continue
        if MODULE_END_TEXT.fullmatch(line):
            depth -= 1
            index += 1
            continue
        match = re.match(r"^VARIABLES?\b(.*)$", line) if depth == 1 else None
        if match is None:
            index += 1
            continue
        pieces = [match.group(1)]
        start = index + 1
        index += 1
        while index < len(lines) and (
            not lines[index].strip() or lines[index][:1].isspace()
        ):
            pieces.append(lines[index])
            index += 1
        declaration_text = "\n".join(pieces)
        names = re.findall(
            r"(?<![A-Za-z0-9_])"
            r"((?:[A-Za-z_][A-Za-z0-9_]*|[0-9]+[A-Za-z_][A-Za-z0-9_]*))"
            r"(?![A-Za-z0-9_])",
            declaration_text,
        )
        for name in names:
            if name in declarations:
                declarations[name].setdefault("duplicate_lines", []).append(start)
                continue
            declarations[name] = {
                "line": start,
                "text": original[start - 1].strip(),
            }
    if depth != 0:
        raise ValueError("source module nesting is unbalanced")
    return declarations


def _direct_extended_modules(source_text: str) -> list[str]:
    source_text = _outer_module_text(source_text)
    stripped = _strip_tla_comments_and_strings(source_text)
    depth = 0
    modules: list[str] = []
    for line in stripped.splitlines():
        if MODULE_HEADER_TEXT.fullmatch(line):
            depth += 1
            continue
        if MODULE_END_TEXT.fullmatch(line):
            depth -= 1
            continue
        match = re.match(r"^EXTENDS\s+(.+)$", line) if depth == 1 else None
        if match is not None:
            modules.extend(
                item.strip() for item in match.group(1).split(",") if item.strip()
            )
    if depth != 0:
        raise ValueError("source module nesting is unbalanced")
    return modules


def _audited_config_operator_scope(
    *,
    probe: dict[str, Any],
    package: Path,
    root: Path,
    assignments: list[dict[str, Any]],
    model_values: dict[str, str],
    source_operator_definitions: dict[str, list[dict[str, Any]]],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Recover a finite operator scope from the pinned cfg companion module.

    TLC model configs conventionally pair ``Model.cfg`` with ``Model.tla``.
    This path is accepted only when that exact local module directly extends
    the oracle, declares precisely the config-only model values, has no state,
    and defines every ``RootConstant <- Operator`` RHS as one single-line,
    nullary expression over those model values.
    """

    operator_assignments = [
        item
        for item in assignments
        if (
            item["operator"] == "<-"
            and item["name"] in probe["constants"]
            and item["value"] not in source_operator_definitions
        )
    ]
    if not operator_assignments:
        return {}, None
    scope_path = package / Path(probe["config_local_path"]).with_suffix(".tla")
    if scope_path.is_symlink() or not scope_path.is_file():
        names = ", ".join(sorted(item["value"] for item in operator_assignments))
        raise ValueError(
            f"{probe['task_id']}: config operator scope module is missing for: "
            f"{names}"
        )
    scope_bytes = scope_path.read_bytes()
    scope_text = scope_bytes.decode("utf-8")
    headers = [
        match.group(1)
        for line in scope_text.splitlines()
        if (match := MODULE_HEADER_TEXT.fullmatch(line)) is not None
    ]
    expected_module = scope_path.stem
    if headers != [expected_module]:
        raise ValueError(f"{probe['task_id']}: config scope module header mismatch")
    scope_extends = set(_direct_extended_modules(scope_text))
    if scope_extends != {probe["module_name"], "TLC"}:
        raise ValueError(
            f"{probe['task_id']}: config scope module must extend exactly the "
            "oracle and TLC"
        )
    if _root_variable_declarations(scope_text):
        raise ValueError(f"{probe['task_id']}: config scope module declares state")
    scope_constants = _root_constant_declarations(scope_text)
    if set(scope_constants) != set(model_values):
        raise ValueError(
            f"{probe['task_id']}: config scope constants differ from audited "
            "config-only model values"
        )
    definitions = _root_operator_definitions(scope_text)
    rhs_names = [item["value"] for item in operator_assignments]
    if len(rhs_names) != len(set(rhs_names)):
        raise ValueError(f"{probe['task_id']}: duplicate config scope operator")
    operators: dict[str, str] = {}
    operator_evidence: list[dict[str, Any]] = []
    for assignment in sorted(operator_assignments, key=lambda item: item["name"]):
        name = assignment["value"]
        found = definitions.get(name, [])
        if len(found) != 1 or found[0]["arity"] != 0:
            raise ValueError(
                f"{probe['task_id']}: config RHS is not one root nullary "
                f"operator in the scope module: {name}"
            )
        definition = found[0]
        text = definition["text"]
        match = re.fullmatch(
            rf"{re.escape(name)}\s*==\s*(.+)", text
        )
        if match is None:
            raise ValueError(
                f"{probe['task_id']}: config scope operator must be single-line: "
                f"{name}"
            )
        expression = match.group(1).strip()
        referenced_names = set(re.findall(r"\b[A-Za-z][A-Za-z0-9_]*\b", expression))
        unknown = sorted(referenced_names - set(scope_constants) - {"TRUE", "FALSE"})
        if unknown:
            raise ValueError(
                f"{probe['task_id']}: config scope operator has unaudited "
                f"identifier dependencies: {name} ({', '.join(unknown)})"
            )
        operators[name] = expression
        operator_evidence.append(
            {
                "constant": assignment["name"],
                "operator": name,
                "config_line": assignment["line"],
                "config_text": assignment["text"],
                "source_line": definition["line"],
                "source_text": text,
                "single_line": True,
                "nullary": True,
            }
        )
    relative = scope_path.relative_to(root)
    return {
        "config_scope_constants": sorted(scope_constants),
        "config_scope_operators": operators,
    }, {
        "module": expected_module,
        "source_path": relative.as_posix(),
        "source_sha256": sha256(scope_bytes),
        "directly_extends_oracle": True,
        "extends": sorted(scope_extends),
        "stateless": True,
        "operators": operator_evidence,
    }


def infer_audited_config_bindings(
    probe: dict[str, Any],
    *,
    root: Path = ROOT,
    include_exported_operator_substitutions: bool = True,
    configured_behavior_substitutions: dict[str, str] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Classify non-root config bindings from exact local source evidence.

    Eligible bindings are either constants declared by a directly extended
    local module or config-only model-value declarations whose left-hand name
    occurs in no local source declaration or definition. Everything else is
    rejected rather than guessed.
    """

    behavior_substitutions = configured_behavior_substitutions or {}
    source_path = root / probe["source_path"]
    package = root / probe["package_path"]
    config_path = package / probe["config_local_path"]
    source_bytes = source_path.read_bytes()
    config_bytes = config_path.read_bytes()
    if sha256(source_bytes) != probe["source_sha256"]:
        raise ValueError(f"{probe['task_id']}: source hash drift")
    if sha256(config_bytes) != probe["config_sha256"]:
        raise ValueError(f"{probe['task_id']}: config hash drift")
    source_text = source_bytes.decode("utf-8")
    root_constants = _root_constant_declarations(source_text)
    definitions = _root_operator_definitions(source_text)
    root_expressions = _root_nullary_operator_expressions(source_text)
    root_operator_environment = _root_operator_expression_environment(
        source_text
    )

    scanned_local_modules: list[dict[str, Any]] = []
    all_local_constant_declarations: dict[str, list[dict[str, Any]]] = {}
    all_local_operator_definitions: dict[str, list[dict[str, Any]]] = {}
    all_local_variable_declarations: dict[str, list[dict[str, Any]]] = {}
    legacy_fixture = "manifest_path" not in probe
    reachable_inventory = _reachable_extends_inventory(probe, root=root)
    dependency_inventory: list[dict[str, Any]] | None = None
    if not reachable_inventory:
        raise ValueError(f"{probe['task_id']}: empty reachable module closure")
    for inventory_item in reachable_inventory:
        module_path = root / inventory_item["local_path"]
        if module_path.is_symlink() or not module_path.is_file():
            raise ValueError(
                f"{probe['task_id']}: local TLA module must be a regular file: "
                f"{module_path.relative_to(package).as_posix()}"
            )
        module_bytes = module_path.read_bytes()
        module_text = _outer_module_text(module_bytes.decode("utf-8"))
        headers = [
            match
            for line in module_text.splitlines()
            if (match := MODULE_HEADER_TEXT.fullmatch(line)) is not None
        ]
        if (
            not headers
            or headers[0].group(1) != inventory_item["module"]
        ):
            raise ValueError(
                f"{probe['task_id']}: local TLA module outer header differs: "
                f"{module_path.relative_to(package).as_posix()}"
            )
        module_name = headers[0].group(1)
        relative = module_path.relative_to(root).as_posix()
        scanned_local_modules.append(
            {
                "module": module_name,
                "source_path": relative,
                "source_sha256": sha256(module_bytes),
            }
        )
        for name, declaration in _root_constant_declarations(module_text).items():
            all_local_constant_declarations.setdefault(name, []).append(
                {
                    **declaration,
                    "module": module_name,
                    "source_path": relative,
                }
            )
        for name, declaration in _root_variable_declarations(module_text).items():
            all_local_variable_declarations.setdefault(name, []).append(
                {
                    **declaration,
                    "module": module_name,
                    "source_path": relative,
                }
            )
        for name, operator_definitions in _root_operator_definitions(
            module_text
        ).items():
            for definition in operator_definitions:
                all_local_operator_definitions.setdefault(name, []).append(
                    {
                        **definition,
                        "module": module_name,
                        "source_path": relative,
                    }
                )

    reachable_module_evidence = list(scanned_local_modules)
    if "manifest_path" in probe:
        scanned_local_modules = [
            {
                "module": item["module"],
                "source_path": item["local_path"],
                "source_sha256": item["sha256"],
            }
            for item in sorted(
                _imported_module_inventory(probe, root=root),
                key=lambda item: item["local_path"],
            )
        ]

    direct_module_names = {
        edge["module"]
        for edge in _module_export_edges(source_text)
        if edge["kind"] == "EXTENDS"
    }
    eligible_inherited_modules = (
        direct_module_names
        if legacy_fixture
        else {
            item["module"]
            for item in reachable_module_evidence
            if item["module"] != probe["module_name"]
        }
    )

    local_module_constants = {
        name: inherited
        for name, declarations in all_local_constant_declarations.items()
        if (
            inherited := [
                item
                for item in declarations
                if item["module"] in eligible_inherited_modules
            ]
        )
    }
    local_module_variables = {
        name: inherited
        for name, declarations in all_local_variable_declarations.items()
        if (
            inherited := [
                item
                for item in declarations
                if item["module"] in eligible_inherited_modules
            ]
        )
    }
    module_evidence = [
        item
        for item in reachable_module_evidence
        if item["module"] in eligible_inherited_modules
    ]

    all_local_names = set(all_local_constant_declarations).union(
        all_local_operator_definitions, all_local_variable_declarations
    )
    parsed_assignments = _constant_assignment_evidence(
        config_bytes.decode("utf-8")
    )
    qualified_assignments = [
        item for item in parsed_assignments if item.get("module_qualifier")
    ]
    assignments = [
        item for item in parsed_assignments if not item.get("module_qualifier")
    ]
    qualified_assignment_evidence: list[dict[str, Any]] = []
    for assignment in qualified_assignments:
        qualifier = assignment["module_qualifier"]
        instance_evidence: list[dict[str, Any]] = []
        for item in reachable_module_evidence:
            module_text = _outer_module_text(
                (root / item["source_path"]).read_text(encoding="utf-8")
            )
            for line_number, raw_line in enumerate(
                _strip_tla_comments_and_strings(module_text).splitlines(),
                start=1,
            ):
                match = re.fullmatch(
                    r"([A-Za-z][A-Za-z0-9_]*)\s*==\s*INSTANCE\s+"
                    r"([A-Za-z][A-Za-z0-9_]*)\s*",
                    raw_line,
                )
                if match is not None and match.group(2) == qualifier:
                    instance_evidence.append(
                        {
                            "owner_module": item["module"],
                            "source_path": item["source_path"],
                            "source_sha256": item["source_sha256"],
                            "source_line": line_number,
                            "source_text": raw_line.strip(),
                            "instance_name": match.group(1),
                            "instantiated_module": match.group(2),
                        }
                    )
        if len(instance_evidence) != 1:
            raise ValueError(
                f"{probe['task_id']}: qualified config assignment module "
                f"must have exactly one reachable named instance: {qualifier}"
            )
        qualified_assignment_evidence.append(
            {**assignment, "named_instance": instance_evidence[0]}
        )
    config_scope_candidate = package / Path(probe["config_local_path"]).with_suffix(
        ".tla"
    )
    config_scope_relative = (
        config_scope_candidate.relative_to(root).as_posix()
        if config_scope_candidate.is_file() and not config_scope_candidate.is_symlink()
        else None
    )
    if config_scope_relative is not None and config_scope_relative not in {
        item["source_path"] for item in reachable_module_evidence
    }:
        scope_bytes = config_scope_candidate.read_bytes()
        scope_text = _outer_module_text(scope_bytes.decode("utf-8"))
        scope_module = config_scope_candidate.stem
        for name, declaration in _root_constant_declarations(scope_text).items():
            all_local_constant_declarations.setdefault(name, []).append(
                {
                    **declaration,
                    "module": scope_module,
                    "source_path": config_scope_relative,
                }
            )
    all_local_names = set(all_local_constant_declarations).union(
        all_local_operator_definitions, all_local_variable_declarations
    )
    by_name: dict[str, list[dict[str, Any]]] = {}
    for assignment in assignments:
        by_name.setdefault(assignment["name"], []).append(assignment)

    inherited: dict[str, str] = {}
    inherited_variables: dict[str, str] = {}
    model_values: dict[str, str] = {}
    entries: list[dict[str, Any]] = []
    root_scope_operators: dict[str, str] = {}
    root_scope_parameters: dict[str, list[str]] = {}
    config_scope_substitutions: dict[str, str] = {}
    config_scope_exported_operators: dict[str, str] = {}
    additional_scope_extends: set[str] = set()
    exported_operator_overrides: dict[str, str] = {}
    module_scoped_operator_overrides: dict[str, dict[str, str]] = {}
    exported_operator_substitutions: dict[str, str] = {}
    exported_constant_substitutions: dict[str, str] = {}
    config_model_value_substitutions: dict[str, str] = {}
    inherited_parameterized: set[str] = set()
    reachable_standard_operator_modules: dict[str, set[str]] = {}
    reachable_local_modules = {
        item["module"] for item in reachable_module_evidence
    }
    for item in reachable_module_evidence:
        module_text = _outer_module_text(
            (root / item["source_path"]).read_text(encoding="utf-8")
        )
        for edge in _module_export_edges(module_text):
            module_name = edge["module"]
            if (
                edge["kind"] != "EXTENDS"
                or module_name in reachable_local_modules
                or module_name not in PINNED_STANDARD_MODULE_OPERATOR_EXPORTS
            ):
                continue
            for operator_name in PINNED_STANDARD_MODULE_OPERATOR_EXPORTS[
                module_name
            ]:
                reachable_standard_operator_modules.setdefault(
                    operator_name, set()
                ).add(module_name)
    for name, declarations in sorted(local_module_constants.items()):
        if name in root_constants:
            continue
        if len(declarations) != 1 or len(
            all_local_constant_declarations.get(name, [])
        ) != 1:
            continue
        declaration = declarations[0]
        arity = declaration["arity"]
        if arity < 1:
            continue
        occurrences = by_name.get(name, [])
        if len(occurrences) != 1:
            raise ValueError(
                f"{probe['task_id']}: inherited parameterized constant {name} "
                "must have exactly one config binding"
            )
        assignment = occurrences[0]
        target_name = assignment["value"]
        if assignment["operator"] != "<-" or re.fullmatch(
            r"[A-Za-z][A-Za-z0-9_]*", target_name
        ) is None:
            raise ValueError(
                f"{probe['task_id']}: inherited parameterized constant {name} "
                "must bind one simple source operator"
            )
        parameters, expression = _root_parameterized_operator_expression(
            source_text, target_name, arity
        )
        if target_name in root_scope_operators:
            raise ValueError(
                f"{probe['task_id']}: duplicate parameterized target: {target_name}"
            )
        root_scope_operators[target_name] = expression
        root_scope_parameters[target_name] = parameters
        inherited[name] = target_name
        exported_constant_substitutions[name] = target_name
        inherited_parameterized.add(name)
        entries.append(
            {
                "kind": "inherited_parameterized_constant",
                "name": name,
                "arity": arity,
                "assigned_operator": target_name,
                "config_line": assignment["line"],
                "config_text": assignment["text"],
                "declaration_module": declaration["module"],
                "declaration_path": declaration["source_path"],
                "declaration_line": declaration["line"],
                "declaration_text": declaration["text"],
                "target_parameters": parameters,
                "target_expression": expression,
                "source_grounded": True,
            }
        )
    for name, declaration in sorted(root_constants.items()):
        arity = declaration["arity"]
        if arity == 0:
            occurrences = by_name.get(name, [])
            if len(occurrences) == 1 and occurrences[0]["operator"] == "<-":
                assignment = occurrences[0]
                target_name = assignment["value"]
                if re.fullmatch(
                    r"[A-Za-z][A-Za-z0-9_]*", target_name
                ) is None:
                    raise ValueError(
                        f"{probe['task_id']}: config model-value substitution "
                        f"RHS must be a simple identifier: {name}"
                    )
                if target_name in root_expressions:
                    config_scope_substitutions[name] = target_name
                    entries.append(
                        {
                            "kind": "root_constant_scope_operator",
                            "name": name,
                            "assigned_operator": target_name,
                            "config_line": assignment["line"],
                            "config_text": assignment["text"],
                            "declaration_line": declaration["line"],
                            "declaration_text": declaration["text"],
                            "target_expression": root_expressions[target_name],
                            "root_constant": True,
                            "rhs_simple_identifier": True,
                            "rhs_exact_source_operator": True,
                        }
                    )
                elif target_name in all_local_operator_definitions:
                    target_definitions = all_local_operator_definitions[target_name]
                    if (
                        len(target_definitions) != 1
                        or target_definitions[0]["arity"] != 0
                    ):
                        raise ValueError(
                            f"{probe['task_id']}: root constant scope target "
                            f"is not one reachable nullary operator: {target_name}"
                        )
                    target = target_definitions[0]
                    if target["module"] == probe["module_name"]:
                        raise ValueError(
                            f"{probe['task_id']}: root constant scope target "
                            f"was not resolved as a root operator: {target_name}"
                        )
                    config_scope_substitutions[name] = target_name
                    config_scope_exported_operators[target_name] = target["module"]
                    entries.append(
                        {
                            "kind": "root_constant_reachable_exported_operator",
                            "name": name,
                            "assigned_operator": target_name,
                            "config_line": assignment["line"],
                            "config_text": assignment["text"],
                            "declaration_line": declaration["line"],
                            "declaration_text": declaration["text"],
                            "target_module": target["module"],
                            "target_path": target["source_path"],
                            "target_line": target["line"],
                            "target_text": target["text"],
                            "root_constant": True,
                            "rhs_simple_identifier": True,
                            "rhs_exact_reachable_export": True,
                            "nullary": True,
                        }
                    )
                elif target_name not in all_local_names:
                    if target_name in by_name:
                        raise ValueError(
                            f"{probe['task_id']}: source-absent substitution "
                            f"target has another config assignment: {target_name}"
                        )
                    if target_name in config_model_value_substitutions.values():
                        raise ValueError(
                            f"{probe['task_id']}: duplicate source-absent "
                            f"substitution target: {target_name}"
                        )
                    config_model_value_substitutions[name] = target_name
                    entries.append(
                        {
                            "kind": "root_constant_source_absent_model_value",
                            "name": name,
                            "assigned_value": target_name,
                            "config_line": assignment["line"],
                            "config_text": assignment["text"],
                            "declaration_line": declaration["line"],
                            "declaration_text": declaration["text"],
                            "root_constant": True,
                            "rhs_simple_identifier": True,
                            "rhs_absent_from_local_source_names": True,
                            "rhs_absent_from_other_config_assignments": True,
                        }
                    )
            continue
        occurrences = by_name.get(name, [])
        if len(occurrences) != 1:
            raise ValueError(
                f"{probe['task_id']}: parameterized constant {name} must "
                "have exactly one finite config binding"
            )
        assignment = occurrences[0]
        if assignment["operator"] != "<-" or re.fullmatch(
            r"[A-Za-z][A-Za-z0-9_]*", assignment["value"]
        ) is None:
            raise ValueError(
                f"{probe['task_id']}: parameterized constant {name} must "
                "use '<-' with a simple operator identifier"
            )
        target_definitions = definitions.get(assignment["value"], [])
        if len(target_definitions) != 1:
            raise ValueError(
                f"{probe['task_id']}: parameterized constant {name} binding "
                "target lacks one auditable root definition"
            )
        target = target_definitions[0]
        if target["arity"] != arity:
            raise ValueError(
                f"{probe['task_id']}: parameterized constant {name} arity "
                "differs from its finite binding target"
            )
        parameters, expression = _root_parameterized_operator_expression(
            source_text, assignment["value"], arity
        )
        single_line = re.fullmatch(
            rf"{re.escape(assignment['value'])}\s*\([^)]*\)\s*==\s*.+",
            target["text"],
        ) is not None
        if (
            len(parameters) != arity
            or len(parameters) != len(set(parameters))
            or any(
                re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", parameter) is None
                for parameter in parameters
            )
        ):
            raise ValueError(
                f"{probe['task_id']}: parameterized constant {name} target "
                "has unsupported formal parameters"
            )
        field_labels = set(
            re.findall(r"\b([A-Za-z][A-Za-z0-9_]*)\s*\|->", expression)
        )
        referenced_names = set(
            re.findall(r"\b[A-Za-z][A-Za-z0-9_]*\b", expression)
        )
        allowed_names = {
            *root_constants,
            *root_operator_environment,
            *all_local_variable_declarations,
            *parameters,
            *field_labels,
            *_bound_expression_identifiers(expression),
            *TLA_EXPRESSION_KEYWORDS,
            *reachable_standard_operator_modules,
        }
        unknown_names = sorted(referenced_names.difference(allowed_names))
        if unknown_names:
            raise ValueError(
                f"{probe['task_id']}: parameterized constant {name} target "
                "has unaudited identifier dependencies: "
                + ", ".join(unknown_names)
            )
        target_name = assignment["value"]
        if target_name in root_scope_operators:
            raise ValueError(
                f"{probe['task_id']}: duplicate parameterized config scope "
                f"operator: {target_name}"
            )
        root_scope_operators[target_name] = expression
        root_scope_parameters[target_name] = parameters
        entries.append(
            {
                "kind": "root_parameterized_constant",
                "name": name,
                "arity": arity,
                "declaration_line": declaration["line"],
                "declaration_text": declaration["text"],
                "assigned_operator": assignment["value"],
                "config_line": assignment["line"],
                "config_text": assignment["text"],
                "target_line": target["line"],
                "target_text": target["text"],
                "target_parameters": parameters,
                "target_expression": expression,
                "single_line": single_line,
                "multiline_body_recovered": not single_line,
            }
        )
    pending_scope_operators = [
        name
        for name in config_scope_substitutions.values()
        if name in root_expressions
    ]
    while pending_scope_operators:
        operator_name = pending_scope_operators.pop(0)
        if operator_name in root_scope_operators:
            continue
        expression = root_expressions[operator_name]
        root_scope_operators[operator_name] = expression
        stripped_expression = _strip_tla_comments_and_strings(expression)
        dependencies = sorted(
            set(re.findall(r"\b[A-Za-z][A-Za-z0-9_]*\b", stripped_expression))
            .intersection(root_expressions)
            .difference(root_scope_operators)
        )
        pending_scope_operators.extend(dependencies)
    for name in sorted(by_name):
        if name in root_constants or name in inherited_parameterized:
            continue
        occurrences = by_name[name]
        if len(occurrences) != 1:
            raise ValueError(
                f"{probe['task_id']}: ambiguous config assignment for {name}"
            )
        assignment = occurrences[0]
        if name in behavior_substitutions:
            target_name = behavior_substitutions[name]
            if assignment["operator"] != "<-" or assignment["value"] != target_name:
                raise ValueError(
                    f"{probe['task_id']}: configured behavior substitution "
                    f"drift: {name}"
                )
            entries.append(
                {
                    "kind": "configured_behavior_substitution",
                    "name": name,
                    "assigned_operator": target_name,
                    "config_line": assignment["line"],
                    "config_text": assignment["text"],
                    "source_grounded_by_configured_spec_alias": True,
                }
            )
            continue
        if assignment["operator"] == "<-":
            target_name = assignment["value"]
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", target_name) is None:
                raise ValueError(
                    f"{probe['task_id']}: exported operator substitution RHS "
                    f"must be a simple identifier: {name}"
                )
            target_definitions = all_local_operator_definitions.get(target_name, [])
            if len(target_definitions) != 1:
                standard_modules = reachable_standard_operator_modules.get(
                    target_name, set()
                )
                if len(target_definitions) != 0 or len(standard_modules) != 1:
                    raise ValueError(
                        f"{probe['task_id']}: exported operator substitution "
                        f"target lacks one reachable definition: {target_name}"
                    )
                standard_module = next(iter(standard_modules))
                target_arity = PINNED_STANDARD_OPERATOR_ARITIES.get(
                    (standard_module, target_name)
                )
                if target_arity is None:
                    raise ValueError(
                        f"{probe['task_id']}: standard operator substitution "
                        f"target lacks a pinned arity: {target_name}"
                    )
                lhs_definitions = all_local_operator_definitions.get(name, [])
                lhs_constants = all_local_constant_declarations.get(name, [])
                lhs_variables = all_local_variable_declarations.get(name, [])
                if (
                    len(lhs_definitions) > 1
                    or len(lhs_constants) > 1
                    or lhs_variables
                    or (lhs_definitions and lhs_constants)
                ):
                    raise ValueError(
                        f"{probe['task_id']}: ambiguous exported operator LHS: "
                        f"{name}"
                    )
                lhs_arities = {
                    item["arity"]
                    for item in [*lhs_definitions, *lhs_constants]
                }
                if lhs_arities and lhs_arities != {target_arity}:
                    raise ValueError(
                        f"{probe['task_id']}: exported operator substitution "
                        f"arity differs: {name} <- {target_name}"
                    )
                if lhs_constants:
                    raise ValueError(
                        f"{probe['task_id']}: a standard operator cannot bind "
                        f"exported constant {name}"
                    )
                if not lhs_definitions:
                    raise ValueError(
                        f"{probe['task_id']}: standard operator substitution "
                        f"LHS lacks one reachable definition: {name}"
                    )
                lhs = lhs_definitions[0]
                exported_operator_substitutions[name] = target_name
                config_scope_exported_operators[target_name] = standard_module
                entries.append(
                    {
                        "kind": "exported_standard_operator_substitution",
                        "name": name,
                        "assigned_operator": target_name,
                        "arity": target_arity,
                        "config_line": assignment["line"],
                        "config_text": assignment["text"],
                        "lhs_resolution": {
                            "kind": "reachable_operator_definition",
                            "module": lhs["module"],
                            "source_path": lhs["source_path"],
                            "source_line": lhs["line"],
                            "source_text": lhs["text"],
                        },
                        "target_resolution": {
                            "kind": "pinned_standard_extends_export",
                            "module": standard_module,
                            "operator": target_name,
                            "public_extends_closure": True,
                        },
                    }
                )
                continue
            target = target_definitions[0]
            target_arity = target["arity"]
            target_source = _outer_module_text(
                (root / target["source_path"]).read_text(encoding="utf-8")
            )
            if target_arity:
                parameters, expression = _root_parameterized_operator_expression(
                    target_source, target_name, target_arity
                )
                single_line = "\n" not in target["text"]
            else:
                parameters = []
                target_match = re.fullmatch(
                    rf"{re.escape(target_name)}\s*==\s*(.+)", target["text"]
                )
                single_line = target_match is not None
                if target_match is not None:
                    expression = target_match.group(1).strip()
                elif (
                    target["module"] == probe["module_name"]
                    and target["source_path"] == probe["source_path"]
                ):
                    expression = (
                        root_expressions.get(target_name)
                        or _root_nullary_operator_expression_ignoring_line_comments(
                            target_source, target_name
                        )
                    )
                else:
                    raise ValueError(
                        f"{probe['task_id']}: exported operator substitution "
                        f"target must be one auditable definition: {target_name}"
                    )
            inline_comment_ignored = "\\*" in expression
            if inline_comment_ignored:
                expression = expression.partition("\\*")[0].strip()
                if not expression:
                    raise ValueError(
                        f"{probe['task_id']}: exported operator substitution "
                        f"target has no expression before inline comment: "
                        f"{target_name}"
                    )
            stripped_expression = _strip_tla_comments_and_strings(expression)
            identifiers = set(
                re.findall(r"\b[A-Za-z][A-Za-z0-9_]*\b", stripped_expression)
            )
            field_labels = set(
                re.findall(
                    r"\b([A-Za-z][A-Za-z0-9_]*)\s*\|->",
                    stripped_expression,
                )
            )
            allowed = {
                *all_local_constant_declarations,
                *all_local_variable_declarations,
                *root_expressions,
                *parameters,
                *_bound_expression_identifiers(stripped_expression),
                *field_labels,
                *TLA_EXPRESSION_KEYWORDS,
            }
            unknown = sorted(identifiers - allowed)
            unresolved: list[str] = []
            for dependency_name in unknown:
                dependency_definitions = all_local_operator_definitions.get(
                    dependency_name, []
                )
                if len(dependency_definitions) != 1:
                    unresolved.append(dependency_name)
                    continue
                dependency = dependency_definitions[0]
                if dependency["module"] == probe["module_name"]:
                    unresolved.append(dependency_name)
                    continue
                # The dependency is reachable. Its module is selected after
                # exact config substitutions and nullary overrides are applied.
            if unresolved:
                raise ValueError(
                    f"{probe['task_id']}: exported operator substitution target "
                    f"has unaudited dependencies: {target_name} "
                    f"({', '.join(unresolved)})"
                )
            lhs_definitions = all_local_operator_definitions.get(name, [])
            lhs_constants = all_local_constant_declarations.get(name, [])
            lhs_variables = all_local_variable_declarations.get(name, [])
            if (
                len(lhs_definitions) > 1
                or len(lhs_constants) > 1
                or lhs_variables
                or (lhs_definitions and lhs_constants)
            ):
                raise ValueError(
                    f"{probe['task_id']}: ambiguous exported operator LHS: {name}"
                )
            lhs_arities = {
                item["arity"] for item in [*lhs_definitions, *lhs_constants]
            }
            if lhs_arities and lhs_arities != {target_arity}:
                raise ValueError(
                    f"{probe['task_id']}: exported operator substitution "
                    f"arity differs: {name} <- {target_name}"
                )
            if lhs_constants:
                lhs = lhs_constants[0]
                lhs_resolution = {
                    "kind": "reachable_constant_declaration",
                    "module": lhs["module"],
                    "source_path": lhs["source_path"],
                    "source_line": lhs["line"],
                    "source_text": lhs["text"],
                    "public_extends_closure": True,
                }
                exported_constant_substitutions[name] = target_name
            elif not lhs_definitions:
                external_edges = sorted(
                    {
                        edge["module"]
                        for item in reachable_inventory
                        for edge in _module_export_edges(
                            (root / item["local_path"]).read_text(encoding="utf-8")
                        )
                        if edge["kind"] == "EXTENDS"
                        and edge["module"]
                        not in {module["module"] for module in reachable_inventory}
                    }
                )
                if not external_edges:
                    raise ValueError(
                        f"{probe['task_id']}: exported operator LHS lacks "
                        f"reachable source or external EXTENDS evidence: {name}"
                    )
                lhs_resolution: dict[str, Any] = {
                    "kind": "external_extends_export",
                    "external_modules": external_edges,
                }
            else:
                lhs = lhs_definitions[0]
                lhs_resolution = {
                    "kind": "reachable_operator_definition",
                    "module": lhs["module"],
                    "source_path": lhs["source_path"],
                    "source_line": lhs["line"],
                    "source_text": lhs["text"],
                }
            if target_name in root_scope_operators:
                raise ValueError(
                    f"{probe['task_id']}: duplicate exported substitution target: "
                    f"{target_name}"
                )
            root_scope_operators[target_name] = expression
            if parameters:
                root_scope_parameters[target_name] = parameters
            if not lhs_constants:
                exported_operator_substitutions[name] = target_name
            entry = {
                    "kind": (
                        "exported_constant_substitution"
                        if lhs_constants
                        else "exported_operator_substitution"
                    ),
                    "name": name,
                    "assigned_operator": target_name,
                    "config_line": assignment["line"],
                    "config_text": assignment["text"],
                    "lhs_resolution": lhs_resolution,
                    "target_module": target["module"],
                    "target_path": target["source_path"],
                    "target_line": target["line"],
                    "target_text": target["text"],
                    "target_expression": expression,
                    "single_line": single_line,
                }
            if target_arity:
                entry["arity"] = target_arity
                entry["parameters"] = parameters
            else:
                entry["nullary"] = True
            if inline_comment_ignored:
                entry["inline_comment_ignored"] = True
            entries.append(entry)
            continue
        if assignment["operator"] != "=":
            if name in all_local_names:
                raise ValueError(
                    f"{probe['task_id']}: non-root source binding must use '=': {name}"
                )
            continue
        inherited_declarations = local_module_constants.get(name, [])
        if inherited_declarations:
            all_constant_occurrences = all_local_constant_declarations.get(
                name, []
            )
            if (
                len(inherited_declarations) != 1
                or len(all_constant_occurrences) != 1
                or name in all_local_operator_definitions
            ):
                raise ValueError(
                    f"{probe['task_id']}: ambiguous inherited constant: {name}"
                )
            inherited[name] = assignment["value"]
            declaration = inherited_declarations[0]
            entries.append(
                {
                    "kind": "directly_extended_constant",
                    "name": name,
                    "assigned_value": assignment["value"],
                    "config_line": assignment["line"],
                    "config_text": assignment["text"],
                    "declaration_module": declaration["module"],
                    "declaration_path": declaration["source_path"],
                    "declaration_line": declaration["line"],
                    "declaration_text": declaration["text"],
                }
            )
            continue
        operator_definitions = all_local_operator_definitions.get(name, [])
        scoped_match = re.fullmatch(
            r"\[([A-Za-z][A-Za-z0-9_]*)\](.+)", assignment["value"]
        )
        if scoped_match is not None:
            if dependency_inventory is None:
                if "manifest_path" not in probe:
                    raise ValueError(
                        f"{probe['task_id']}: module-scoped operator override "
                        "requires a pinned manifest"
                    )
                dependency_inventory = _reachable_dependency_inventory(
                    probe, root=root
                )
            module_name = scoped_match.group(1)
            expression = scoped_match.group(2).strip()
            matching_modules = [
                item
                for item in dependency_inventory
                if item["module"] == module_name
            ]
            if len(matching_modules) != 1:
                raise ValueError(
                    f"{probe['task_id']}: module-scoped operator override "
                    f"module is not uniquely reachable: {module_name}"
                )
            module_item = matching_modules[0]
            module_text = _outer_module_text(
                (root / module_item["local_path"]).read_text(encoding="utf-8")
            )
            matching_definitions = _root_operator_definitions(module_text).get(
                name, []
            )
            if (
                len(matching_definitions) != 1
                or matching_definitions[0]["arity"] != 0
            ):
                raise ValueError(
                    f"{probe['task_id']}: module-scoped operator override "
                    f"does not resolve uniquely: {name} in {module_name}"
                )
            if not _toolbox_finite_expression(expression):
                raise ValueError(
                    f"{probe['task_id']}: module-scoped operator override "
                    f"is not an exact finite literal: {name}"
                )
            definition = matching_definitions[0]
            module_scoped_operator_overrides[name] = {
                "module": module_name,
                "expression": expression,
            }
            entries.append(
                {
                    "kind": "module_scoped_operator_override",
                    "name": name,
                    "module": module_name,
                    "expression": expression,
                    "config_line": assignment["line"],
                    "config_text": assignment["text"],
                    "declaration_module": module_name,
                    "declaration_path": module_item["local_path"],
                    "declaration_sha256": module_item["sha256"],
                    "declaration_line": definition["line"],
                    "declaration_text": definition["text"],
                    "dependency_path": module_item["dependency_path"],
                    "nullary": True,
                    "rhs_exact_finite_literal": True,
                }
            )
            continue
        if operator_definitions and assignment["value"] == name:
            if len(operator_definitions) != 1 or operator_definitions[0]["arity"] != 0:
                raise ValueError(
                    f"{probe['task_id']}: ambiguous exported nullary override: {name}"
                )
            definition = operator_definitions[0]
            exported_operator_overrides[name] = name
            entries.append(
                {
                    "kind": "exported_nullary_operator_override",
                    "name": name,
                    "assigned_value": name,
                    "config_line": assignment["line"],
                    "config_text": assignment["text"],
                    "declaration_module": definition["module"],
                    "declaration_path": definition["source_path"],
                    "declaration_line": definition["line"],
                    "declaration_text": definition["text"],
                    "nullary": True,
                    "self_assignment": True,
                }
            )
            continue
        if operator_definitions:
            if (
                len(operator_definitions) != 1
                or operator_definitions[0]["arity"] != 0
            ):
                raise ValueError(
                    f"{probe['task_id']}: ambiguous exported nullary "
                    f"literal override: {name}"
                )
            value = assignment["value"]
            if not _toolbox_finite_expression(value):
                raise ValueError(
                    f"{probe['task_id']}: exported nullary override is not "
                    f"an exact finite expression: {name}"
                )
            definition = operator_definitions[0]
            exported_operator_overrides[name] = value
            entries.append(
                {
                    "kind": "exported_nullary_operator_literal_override",
                    "name": name,
                    "assigned_value": value,
                    "config_line": assignment["line"],
                    "config_text": assignment["text"],
                    "declaration_module": definition["module"],
                    "declaration_path": definition["source_path"],
                    "declaration_line": definition["line"],
                    "declaration_text": definition["text"],
                    "nullary": True,
                    "rhs_exact_finite_expression": True,
                }
            )
            continue
        if name in definitions:
            raise ValueError(
                f"{probe['task_id']}: root operator requires the nullary "
                f"override retry: {name}"
            )
        if name in all_local_names:
            locations = sorted(
                {
                    item["source_path"]
                    for item in [
                        *all_local_constant_declarations.get(name, []),
                        *all_local_operator_definitions.get(name, []),
                        *all_local_variable_declarations.get(name, []),
                    ]
                }
            )
            scope_declarations = all_local_constant_declarations.get(name, [])
            if not (
                config_scope_relative is not None
                and locations == [config_scope_relative]
                and len(scope_declarations) == 1
                and not all_local_operator_definitions.get(name)
                and not all_local_variable_declarations.get(name)
            ):
                raise ValueError(
                    f"{probe['task_id']}: config-only model-value name exists "
                    f"in another local module: {name} ({', '.join(locations)})"
                )
        value = assignment["value"]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", value):
            raise ValueError(
                f"{probe['task_id']}: config-only model value is not a "
                f"simple identifier: {name}"
            )
        model_values[name] = value
        entry = {
                "kind": (
                    "config_scope_model_value"
                    if name in all_local_names
                    else "config_only_model_value"
                ),
                "name": name,
                "assigned_value": value,
                "config_line": assignment["line"],
                "config_text": assignment["text"],
                "absent_from_local_source_names": name not in all_local_names,
            }
        if name in all_local_names:
            declaration = all_local_constant_declarations[name][0]
            entry.update(
                {
                    "declaration_module": declaration["module"],
                    "declaration_path": declaration["source_path"],
                    "declaration_line": declaration["line"],
                    "declaration_text": declaration["text"],
                }
            )
        entries.append(entry)

    imported_module_constants: dict[str, set[str]] = {}
    if "manifest_path" in probe:
        for item in _imported_module_inventory(probe, root=root):
            module_text = _outer_module_text(
                (root / item["local_path"]).read_text(encoding="utf-8")
            )
            imported_module_constants[item["module"]] = set(
                _root_constant_declarations(module_text)
            )

    pending_scope_operators = list(root_scope_operators)
    while pending_scope_operators:
        operator_name = pending_scope_operators.pop(0)
        expression = root_scope_operators[operator_name]
        identifiers = set(
            re.findall(
                r"\b[A-Za-z][A-Za-z0-9_]*\b",
                _strip_tla_comments_and_strings(expression),
            )
        )
        dependencies = identifiers.intersection(root_operator_environment)
        for module_name in _instance_module_identifiers(expression):
            if module_name not in imported_module_constants:
                raise ValueError(
                    f"{probe['task_id']}: copied config operator instances "
                    f"an unpinned module: {operator_name} ({module_name})"
                )
            dependencies.update(
                imported_module_constants[module_name]
                .difference(root_constants)
                .intersection(root_operator_environment)
            )
        dependencies = sorted(dependencies.difference(root_scope_operators))
        for dependency in dependencies:
            parameters, dependency_expression = root_operator_environment[
                dependency
            ]
            root_scope_operators[dependency] = dependency_expression
            if parameters:
                root_scope_parameters[dependency] = parameters
        pending_scope_operators.extend(dependencies)
    copied_constant_substitutions = {
        **config_scope_substitutions,
        **exported_constant_substitutions,
    }
    for operator_name, expression in list(root_scope_operators.items()):
        shadowed = set(root_scope_parameters.get(operator_name, []))
        for constant_name, target_name in copied_constant_substitutions.items():
            if constant_name in shadowed:
                continue
            expression = re.sub(
                rf"\b{re.escape(constant_name)}\b", target_name, expression
            )
        for override_name in exported_operator_overrides:
            if override_name in shadowed:
                continue
            expression = re.sub(
                rf"\b{re.escape(override_name)}\b",
                f"SemanticOverride_{override_name}",
                expression,
            )
        root_scope_operators[operator_name] = expression
    additional_scope_extends.clear()
    for operator_name, expression in root_scope_operators.items():
        parameters = set(root_scope_parameters.get(operator_name, []))
        identifiers = set(
            re.findall(
                r"\b[A-Za-z][A-Za-z0-9_]*\b",
                _strip_tla_comments_and_strings(expression),
            )
        )
        local_names = {
            *all_local_constant_declarations,
            *all_local_variable_declarations,
            *root_scope_operators,
            *parameters,
            *_bound_expression_identifiers(expression),
            *TLA_EXPRESSION_KEYWORDS,
            *_instance_module_identifiers(expression),
            *_qualified_member_identifiers(expression),
            *(f"SemanticOverride_{name}" for name in exported_operator_overrides),
            *re.findall(
                r"\b([A-Za-z][A-Za-z0-9_]*)\s*\|->", expression
            ),
        }
        for dependency_name in sorted(identifiers - local_names):
            definitions = all_local_operator_definitions.get(dependency_name, [])
            if len(definitions) != 1:
                standard_modules = reachable_standard_operator_modules.get(
                    dependency_name, set()
                )
                if len(standard_modules) == 1:
                    additional_scope_extends.update(standard_modules)
                    continue
                raise ValueError(
                    f"{probe['task_id']}: copied config operator has "
                    f"unaudited dependency: {operator_name} ({dependency_name})"
                )
            dependency = definitions[0]
            if dependency["module"] == probe["module_name"]:
                raise ValueError(
                    f"{probe['task_id']}: copied config operator depends on "
                    f"uncopied root operator: {operator_name} ({dependency_name})"
                )
            additional_scope_extends.add(dependency["module"])
    ordered_scope_operators: dict[str, str] = {}
    visiting: set[str] = set()

    def add_scope_operator(name: str) -> None:
        if name in ordered_scope_operators:
            return
        if name in visiting:
            raise ValueError(
                f"{probe['task_id']}: cyclic root config operator dependency: "
                f"{name}"
            )
        visiting.add(name)
        dependencies = sorted(
            set(
                re.findall(
                    r"\b[A-Za-z][A-Za-z0-9_]*\b",
                    _strip_tla_comments_and_strings(
                        root_scope_operators[name]
                    ),
                )
            ).intersection(root_scope_operators)
        )
        implicit_instance_dependencies: set[str] = set()
        for module_name in _instance_module_identifiers(
            root_scope_operators[name]
        ):
            implicit_instance_dependencies.update(
                imported_module_constants.get(module_name, set()).intersection(
                    root_scope_operators
                )
            )
        dependencies = sorted(
            set(dependencies).union(implicit_instance_dependencies)
        )
        for dependency in dependencies:
            add_scope_operator(dependency)
        visiting.remove(name)
        ordered_scope_operators[name] = root_scope_operators[name]

    for operator_name in root_scope_operators:
        add_scope_operator(operator_name)
    root_scope_operators = ordered_scope_operators

    config_scope, config_scope_evidence = _audited_config_operator_scope(
        probe=probe,
        package=package,
        root=root,
        assignments=assignments,
        model_values=model_values,
        source_operator_definitions=all_local_operator_definitions,
    )
    if config_scope_exported_operators:
        config_scope["config_scope_exported_operators"] = sorted(
            config_scope_exported_operators
        )
        config_scope["config_scope_extends"] = sorted(
            set(config_scope.get("config_scope_extends", [])).union(
                config_scope_exported_operators.values()
            )
        )
    # A source-absent RHS is initially conservative because the finite scope
    # module is audited only after the root assignments. Once that exact
    # stateless module proves the RHS is an operator, classify the binding as
    # an operator substitution rather than inventing a same-named model value.
    audited_scope_operator_names = set(
        config_scope.get("config_scope_operators", {})
    )
    for constant_name, target_name in list(
        config_model_value_substitutions.items()
    ):
        if target_name not in audited_scope_operator_names:
            continue
        del config_model_value_substitutions[constant_name]
        config_scope_substitutions[constant_name] = target_name
        matching_entries = [
            entry
            for entry in entries
            if entry.get("name") == constant_name
            and entry.get("kind") == "root_constant_source_absent_model_value"
        ]
        if len(matching_entries) != 1:
            raise ValueError(
                f"{probe['task_id']}: config scope substitution evidence is "
                f"ambiguous: {constant_name}"
            )
        entry = matching_entries[0]
        entry["kind"] = "root_constant_config_scope_operator"
        entry["assigned_operator"] = entry.pop("assigned_value")
        entry.pop("rhs_absent_from_local_source_names")
        entry.pop("rhs_absent_from_other_config_assignments")
        entry["rhs_exact_audited_scope_operator"] = True
    overlapping_scope_operators = sorted(
        set(root_scope_operators).intersection(
            config_scope.get("config_scope_operators", {})
        )
    )
    if overlapping_scope_operators:
        raise ValueError(
            f"{probe['task_id']}: duplicate audited config scope operator: "
            + ", ".join(overlapping_scope_operators)
        )
    if root_scope_operators:
        config_scope["config_scope_operators"] = {
            **root_scope_operators,
            **config_scope.get("config_scope_operators", {}),
        }
        if root_scope_parameters:
            config_scope["config_scope_operator_parameters"] = (
                root_scope_parameters
            )
        local_module_names = {
            item["module"] for item in reachable_inventory
        }
        external_scope_edges: list[dict[str, Any]] = []
        for item in reachable_inventory:
            module_text = _outer_module_text(
                (root / item["local_path"]).read_text(encoding="utf-8")
            )
            for edge in _module_export_edges(module_text):
                if (
                    edge["kind"] == "EXTENDS"
                    and edge["module"] not in local_module_names
                    and edge["module"] not in {"TLC", "Naturals"}
                ):
                    external_scope_edges.append(
                        {
                            "owner_module": item["module"],
                            "owner_path": item["local_path"],
                            "owner_sha256": item["sha256"],
                            "module": edge["module"],
                            "kind": "EXTENDS",
                        }
                    )
        if additional_scope_extends:
            config_scope["config_scope_extends"] = sorted(
                set(config_scope.get("config_scope_extends", [])).union(
                    additional_scope_extends
                )
            )

    original_variables = list(probe["variables"])
    root_variables = _root_variable_declarations(source_text)
    for name in sorted(local_module_variables):
        inherited_declarations = local_module_variables[name]
        all_variable_occurrences = all_local_variable_declarations.get(name, [])
        if (
            len(inherited_declarations) != 1
            or len(all_variable_occurrences) != 1
            or name in all_local_constant_declarations
            or name in all_local_operator_definitions
            or name in root_variables
        ):
            raise ValueError(
                f"{probe['task_id']}: ambiguous inherited variable: {name}"
            )
        inherited_variables[name] = name
        declaration = inherited_declarations[0]
        entries.append(
            {
                "kind": "directly_extended_variable",
                "name": name,
                "assigned_value": name,
                "declaration_module": declaration["module"],
                "declaration_path": declaration["source_path"],
                "declaration_line": declaration["line"],
                "declaration_text": declaration["text"],
            }
        )

    original_variable_set = set(original_variables)
    if original_variable_set != set(root_variables) and original_variable_set != set(
        root_variables
    ).union(inherited_variables):
        raise ValueError(f"{probe['task_id']}: declared variable evidence drift")

    original_constants = list(probe["constants"])
    original_set = set(original_constants)
    expected_enriched_constants = set(root_constants).union(inherited).difference(
        exported_constant_substitutions
    )
    if (
        original_set != set(root_constants)
        and original_set != set(root_constants).union(inherited)
        and original_set != expected_enriched_constants
    ):
        raise ValueError(f"{probe['task_id']}: declared constant evidence drift")
    enriched = {
        "constants": [
            *original_constants,
            *sorted(
                set(inherited)
                - set(original_constants)
                - set(exported_constant_substitutions)
            ),
        ],
        "variables": [
            *original_variables,
            *sorted(set(inherited_variables) - set(original_variables)),
        ],
        "parameterized_constant_arities": {
            name: declaration["arity"]
            for name, declaration in sorted(
                {
                    **root_constants,
                    **{
                        name: declarations[0]
                        for name, declarations in local_module_constants.items()
                        if name in inherited
                    },
                }.items()
            )
            if declaration["arity"] > 0
            and name not in exported_constant_substitutions
        },
        "config_model_values": model_values,
        "config_model_value_substitutions": (
            config_model_value_substitutions
        ),
        "config_scope_substitutions": config_scope_substitutions,
        "inherited_constant_bindings": inherited,
        "inherited_variable_bindings": inherited_variables,
        "nullary_operator_overrides": exported_operator_overrides,
        "module_scoped_operator_overrides": module_scoped_operator_overrides,
        "configured_behavior_substitutions": behavior_substitutions,
        **config_scope,
    }
    if include_exported_operator_substitutions:
        enriched["exported_operator_substitutions"] = (
            exported_operator_substitutions
        )
    enriched["exported_constant_substitutions"] = (
        exported_constant_substitutions
    )
    evidence = {
        "mode": CONFIG_BINDING_RETRY_MODE,
        "source_path": probe["source_path"],
        "source_sha256": probe["source_sha256"],
        "config_local_path": probe["config_local_path"],
        "config_sha256": probe["config_sha256"],
        "direct_local_modules": module_evidence,
        "scanned_local_modules": scanned_local_modules,
        "reachable_extends_modules": reachable_module_evidence,
        "assignments": entries,
    }
    if qualified_assignment_evidence:
        evidence["qualified_config_assignments"] = (
            qualified_assignment_evidence
        )
    if config_scope_evidence is not None:
        evidence["config_operator_scope"] = config_scope_evidence
    if root_scope_operators:
        root_operator_environment = {
            "module": probe["module_name"],
            "source_path": probe["source_path"],
            "source_sha256": probe["source_sha256"],
            "operators": [
                {
                    "name": name,
                    "parameters": root_scope_parameters.get(name, []),
                    "expression": expression,
                }
                for name, expression in root_scope_operators.items()
            ],
        }
        if external_scope_edges:
            root_operator_environment["external_extends"] = external_scope_edges
        evidence["root_operator_environment"] = root_operator_environment
    return enriched, evidence


def _constant_assignment_evidence(config_text: str) -> list[dict[str, Any]]:
    """Parse simple identifier assignments in TLC CONSTANT(S) blocks."""

    assignments: list[dict[str, Any]] = []
    collecting = False
    lines = config_text.splitlines()
    line_index = 0
    while line_index < len(lines):
        raw_line = lines[line_index]
        line_number = line_index + 1
        line = raw_line.strip()
        directive = CONFIG_DIRECTIVE.match(line)
        assignment_after_directive = (
            re.match(r"^[A-Za-z][A-Za-z0-9_]*\s*(?:=|<-)", line)
            if collecting
            else None
        )
        if directive is not None and assignment_after_directive is None:
            collecting = directive.group(1).upper() in {"CONSTANT", "CONSTANTS"}
        if not collecting:
            line_index += 1
            continue
        constant_prefix = re.match(r"^CONSTANTS?\b(.*)$", line, re.IGNORECASE)
        if constant_prefix is not None:
            line = constant_prefix.group(1).strip()
            if not line:
                line_index += 1
                continue
        qualified_match = re.fullmatch(
            r"([A-Za-z][A-Za-z0-9_]*)\s*<-\s*"
            r"\[([A-Za-z][A-Za-z0-9_]*)\]\s*"
            r"([A-Za-z][A-Za-z0-9_]*)",
            line,
        )
        if qualified_match is not None:
            assignments.append(
                {
                    "name": qualified_match.group(1),
                    "operator": "<-",
                    "value": qualified_match.group(3),
                    "module_qualifier": qualified_match.group(2),
                    "line": line_number,
                    "text": raw_line.strip(),
                }
            )
            line_index += 1
            continue
        match = SIMPLE_CONFIG_ASSIGNMENT.fullmatch(line)
        if match is None:
            line_index += 1
            continue
        value = match.group(3)
        if value in {"{", "<<"}:
            pieces = [value]
            balance = 1
            closing = "}" if value == "{" else ">>"
            opening = value
            continuation_index = line_index + 1
            while continuation_index < len(lines) and balance > 0:
                continuation = lines[continuation_index]
                uncommented = continuation.partition("\\*")[0].strip()
                if uncommented:
                    pieces.append(uncommented)
                    balance += uncommented.count(opening)
                    balance -= uncommented.count(closing)
                continuation_index += 1
            candidate_value = " ".join(pieces)
            if balance != 0 or not _toolbox_finite_expression(candidate_value):
                candidate_value = value
            else:
                value = candidate_value
                line_index = continuation_index - 1
        assignments.append(
            {
                "name": match.group(1),
                "operator": match.group(2),
                "value": value,
                "line": line_number,
                "text": raw_line.strip(),
            }
        )
        line_index += 1
    return assignments


def infer_audited_nullary_self_overrides(
    probe: dict[str, Any],
    *,
    root: Path = ROOT,
) -> tuple[dict[str, str], dict[str, Any]]:
    """Infer exact, source-verified `Op = Op` TLC model-value bindings.

    The inference is intentionally fail-closed. Any assignment that looks like
    an override candidate but is not an unambiguous root-level nullary
    operator self-assignment rejects the retry instead of being ignored.
    """

    source_path = root / probe["source_path"]
    package = root / probe["package_path"]
    config_path = package / probe["config_local_path"]
    source_bytes = source_path.read_bytes()
    config_bytes = config_path.read_bytes()
    if sha256(source_bytes) != probe["source_sha256"]:
        raise ValueError(f"{probe['task_id']}: source hash drift")
    if sha256(config_bytes) != probe["config_sha256"]:
        raise ValueError(f"{probe['task_id']}: config hash drift")
    source_text = source_bytes.decode("utf-8")
    config_text = config_bytes.decode("utf-8")
    definitions = _root_operator_definitions(source_text)
    assignments = _constant_assignment_evidence(config_text)
    by_name: dict[str, list[dict[str, Any]]] = {}
    for assignment in assignments:
        by_name.setdefault(assignment["name"], []).append(assignment)

    declared_constants = set(probe["constants"])
    declared_variables = set(probe["variables"])
    unsafe = {
        *WRAPPER_RESERVED_IDENTIFIERS,
        probe["module_name"],
        "Solution",
        "Init",
        "Next",
        *declared_variables,
    }
    overrides: dict[str, str] = {}
    entries: list[dict[str, Any]] = []
    candidate_names = {
        assignment["name"]
        for assignment in assignments
        if assignment["name"] in definitions
        or assignment["name"] == assignment["value"]
    }
    for name in sorted(candidate_names):
        occurrences = by_name[name]
        if len(occurrences) != 1:
            raise ValueError(
                f"{probe['task_id']}: ambiguous config assignment for {name}"
            )
        assignment = occurrences[0]
        if name in declared_constants:
            raise ValueError(
                f"{probe['task_id']}: {name} is a declared constant, not a "
                "nullary operator override"
            )
        if name in unsafe or name.startswith("SemanticOverride_"):
            raise ValueError(
                f"{probe['task_id']}: unsafe nullary operator collision: {name}"
            )
        generated_binding = f"SemanticOverride_{name}"
        if generated_binding in {
            *declared_constants,
            *declared_variables,
            *candidate_names,
            *WRAPPER_RESERVED_IDENTIFIERS,
        }:
            raise ValueError(
                f"{probe['task_id']}: generated nullary operator binding "
                f"collision: {generated_binding}"
            )
        if assignment["operator"] != "=" or assignment["value"] != name:
            raise ValueError(
                f"{probe['task_id']}: {name} is not an exact self assignment"
            )
        operator_definitions = definitions.get(name, [])
        if (
            len(operator_definitions) != 1
            or operator_definitions[0]["arity"] != 0
        ):
            raise ValueError(
                f"{probe['task_id']}: {name} is not one unambiguous "
                "root-level nullary operator"
            )
        definition = operator_definitions[0]
        overrides[name] = name
        entries.append(
            {
                "operator": name,
                "assigned_value": name,
                "config_line": assignment["line"],
                "config_text": assignment["text"],
                "source_line": definition["line"],
                "source_text": definition["text"],
                "root_level": True,
                "nullary": True,
                "self_assignment": True,
            }
        )
    evidence = {
        "mode": NULLARY_OVERRIDE_RETRY_MODE,
        "source_path": probe["source_path"],
        "source_sha256": probe["source_sha256"],
        "config_local_path": probe["config_local_path"],
        "config_sha256": probe["config_sha256"],
        "assignments": entries,
    }
    return overrides, evidence


def infer_audited_nullary_model_value_overrides(
    probe: dict[str, Any],
    *,
    root: Path = ROOT,
) -> tuple[dict[str, str], dict[str, Any]]:
    """Infer exact root-nullary ``Op = modelValue`` TLC bindings.

    This is deliberately distinct from the older self-assignment retry.  A
    RHS is accepted only when it is a simple, source-absent identifier with no
    other config assignment.  The semantic wrapper can then rename the config
    declaration and substitute that declaration into both module instances.
    """

    source_path = root / probe["source_path"]
    package = root / probe["package_path"]
    config_path = package / probe["config_local_path"]
    source_bytes = source_path.read_bytes()
    config_bytes = config_path.read_bytes()
    if sha256(source_bytes) != probe["source_sha256"]:
        raise ValueError(f"{probe['task_id']}: source hash drift")
    if sha256(config_bytes) != probe["config_sha256"]:
        raise ValueError(f"{probe['task_id']}: config hash drift")

    source_text = source_bytes.decode("utf-8")
    definitions = _root_operator_definitions(source_text)
    assignments = _constant_assignment_evidence(config_bytes.decode("utf-8"))
    by_name: dict[str, list[dict[str, Any]]] = {}
    for assignment in assignments:
        by_name.setdefault(assignment["name"], []).append(assignment)

    declared_constants = set(probe["constants"])
    declared_variables = set(probe["variables"])
    source_names = set(
        re.findall(
            r"\b[A-Za-z][A-Za-z0-9_]*\b",
            _strip_tla_comments_and_strings(source_text),
        )
    ).union({
        *declared_constants,
        *declared_variables,
        *definitions,
    })
    unsafe = {
        *WRAPPER_RESERVED_IDENTIFIERS,
        probe["module_name"],
        "Solution",
        "Init",
        "Next",
        *declared_variables,
    }
    candidate_names = sorted(set(by_name).intersection(definitions))
    if not candidate_names:
        raise ValueError(
            f"{probe['task_id']}: no root nullary model-value assignment"
        )

    overrides: dict[str, str] = {}
    entries: list[dict[str, Any]] = []
    assigned_values: set[str] = set()
    for name in candidate_names:
        occurrences = by_name[name]
        if len(occurrences) != 1:
            raise ValueError(
                f"{probe['task_id']}: ambiguous config assignment for {name}"
            )
        assignment = occurrences[0]
        if name in declared_constants:
            raise ValueError(
                f"{probe['task_id']}: {name} is a declared constant, not a "
                "nullary operator override"
            )
        if name in unsafe or name.startswith("SemanticOverride_"):
            raise ValueError(
                f"{probe['task_id']}: unsafe nullary operator collision: {name}"
            )
        generated_binding = f"SemanticOverride_{name}"
        if generated_binding in {
            *source_names,
            *by_name,
            *WRAPPER_RESERVED_IDENTIFIERS,
        }:
            raise ValueError(
                f"{probe['task_id']}: generated nullary operator binding "
                f"collision: {generated_binding}"
            )
        operator_definitions = definitions[name]
        if (
            len(operator_definitions) != 1
            or operator_definitions[0]["arity"] != 0
        ):
            raise ValueError(
                f"{probe['task_id']}: {name} is not one unambiguous "
                "root-level nullary operator"
            )
        value = assignment["value"]
        if (
            assignment["operator"] != "="
            or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", value) is None
            or value == name
        ):
            raise ValueError(
                f"{probe['task_id']}: {name} is not an exact non-self "
                "identifier model-value assignment"
            )
        if value in source_names or value in unsafe:
            raise ValueError(
                f"{probe['task_id']}: model-value RHS collides with local "
                f"source identifier: {value}"
            )
        if value in by_name:
            raise ValueError(
                f"{probe['task_id']}: model-value RHS has another config "
                f"assignment: {value}"
            )
        if value in assigned_values:
            raise ValueError(
                f"{probe['task_id']}: duplicate nullary model-value RHS: {value}"
            )
        assigned_values.add(value)
        definition = operator_definitions[0]
        overrides[name] = value
        entries.append(
            {
                "operator": name,
                "assigned_value": value,
                "config_line": assignment["line"],
                "config_text": assignment["text"],
                "source_line": definition["line"],
                "source_text": definition["text"],
                "root_level": True,
                "nullary": True,
                "rhs_simple_identifier": True,
                "rhs_absent_from_local_source_names": True,
                "rhs_absent_from_other_config_assignments": True,
                "self_assignment": False,
            }
        )

    return overrides, {
        "mode": NULLARY_MODEL_VALUE_OVERRIDE_RETRY_MODE,
        "source_path": probe["source_path"],
        "source_sha256": probe["source_sha256"],
        "config_local_path": probe["config_local_path"],
        "config_sha256": probe["config_sha256"],
        "assignments": entries,
    }


def semantic_contract(probe: dict[str, Any]) -> dict[str, Any]:
    contract = {
        "schema_version": "1.0",
        "oracle_module": probe["module_name"],
        "candidate_module": "Solution",
        "constants": probe["constants"],
        "variables": probe["variables"],
        "init_operator": "Init",
        "next_operator": "Next",
        "allow_stuttering": True,
    }
    for key in (
        "oracle_init_operator_path",
        "oracle_next_operator_path",
        "candidate_init_operator_path",
        "candidate_next_operator_path",
        "oracle_state_constraints",
        "oracle_action_constraints",
        "candidate_state_constraints",
        "candidate_action_constraints",
        "config_scope_extends",
        "config_scope_exported_operators",
    ):
        if probe.get(key):
            contract[key] = probe[key]
    overrides = probe.get("nullary_operator_overrides", {})
    if overrides:
        contract["nullary_operator_overrides"] = overrides
    scoped_overrides = probe.get("module_scoped_operator_overrides", {})
    if scoped_overrides:
        contract["module_scoped_operator_overrides"] = scoped_overrides
    parameterized = probe.get("parameterized_constant_arities", {})
    if parameterized:
        contract["parameterized_constant_arities"] = parameterized
    model_values = probe.get("config_model_values", {})
    if model_values:
        contract["config_model_values"] = model_values
    model_value_substitutions = probe.get(
        "config_model_value_substitutions", {}
    )
    if model_value_substitutions:
        contract["config_model_value_substitutions"] = (
            model_value_substitutions
        )
    scope_constants = probe.get("config_scope_constants", [])
    if scope_constants:
        contract["config_scope_constants"] = scope_constants
    scope_operators = probe.get("config_scope_operators", {})
    if scope_operators:
        contract["config_scope_operators"] = scope_operators
    scope_operator_parameters = probe.get(
        "config_scope_operator_parameters", {}
    )
    if scope_operator_parameters:
        contract["config_scope_operator_parameters"] = (
            scope_operator_parameters
        )
    scope_substitutions = probe.get("config_scope_substitutions", {})
    if scope_substitutions:
        contract["config_scope_substitutions"] = scope_substitutions
    behavior_substitutions = probe.get(
        "configured_behavior_substitutions", {}
    )
    if behavior_substitutions:
        contract["configured_behavior_substitutions"] = (
            behavior_substitutions
        )
    substitutions = probe.get("exported_operator_substitutions", {})
    if substitutions:
        contract["exported_operator_substitutions"] = substitutions
    constant_substitutions = probe.get("exported_constant_substitutions", {})
    if constant_substitutions:
        contract["exported_constant_substitutions"] = constant_substitutions
    return contract


def classify_result(
    *, returncode: int, payload: dict[str, Any] | None, stderr: str
) -> tuple[str, str | None]:
    if payload is None:
        return "infrastructure_error", stderr[-2000:] or "no JSON result"
    if payload.get("official_pass", "missing") is not None:
        return "infrastructure_error", "evaluator did not preserve official_pass=null"
    gates = payload.get("gates", {})
    verdicts = [
        (gate.get("tlc") or {}).get("verdict")
        for gate in gates.values()
        if isinstance(gate, dict)
    ]
    timed_out = any(
        (gate.get("sany") or {}).get("timed_out")
        or (gate.get("tlc") or {}).get("timed_out")
        for gate in gates.values()
        if isinstance(gate, dict)
    )
    if "timeout" in verdicts or timed_out:
        return "timeout", None
    if returncode == 0 and payload.get("semantic_pass") is True:
        return "pass", None
    return "infrastructure_error", (
        "exact identity probe did not pass: " + ", ".join(map(str, verdicts))
    )


def _safe_exact_config_setup_error(error: ValueError) -> tuple[str, str]:
    """Map exact-config setup errors to stable, non-sensitive diagnostics."""

    detail = str(error)
    if "exactly one SPECIFICATION directive" in detail:
        return (
            "exact_config_specification_missing_or_ambiguous",
            "The pinned TLC configuration does not contain exactly one usable "
            "SPECIFICATION directive.",
        )
    if "configured SPECIFICATION" in detail:
        return (
            "exact_config_specification_invalid",
            "The pinned TLC SPECIFICATION directive is not a supported operator "
            "reference.",
        )
    if "must begin with canonical" in detail:
        return (
            "exact_config_temporal_composition_unsupported",
            "The configured temporal formula is outside the evaluator's supported "
            "canonical Init /\\ [][Next]_state form.",
        )
    if (
        "configured state constraint" in detail
        or "configured action constraint" in detail
    ):
        return (
            "exact_config_constraint_unsupported",
            "The pinned TLC configuration uses a state or action constraint form "
            "that the exact-config adapter does not support.",
        )
    return (
        "exact_config_setup_unsupported",
        "The pinned source and TLC configuration could not be connected by the "
        "exact-config evaluator adapter.",
    )


def exact_config_setup_failure_record(
    probe: dict[str, Any],
    error: ValueError,
    *,
    root: Path = ROOT,
) -> dict[str, Any]:
    """Return a neutral task record when audited exact-config setup cannot run."""

    source = (root / probe["source_path"]).read_bytes()
    _, rename = verified_header_rename(source, probe["module_name"])
    error_code, message = _safe_exact_config_setup_error(error)
    return {
        **probe,
        "selection_rank": None,
        "classification": "evaluator_infrastructure",
        "error_code": error_code,
        "error": message,
        "setup_stage": "audited_exact_config",
        "header_rename": rename,
        "scope": {
            "source_config_local_path": probe["config_local_path"],
            "source_config_upstream_path": probe["config_upstream_path"],
            "source_config_sha256": probe["config_sha256"],
        },
        "directions": {},
        "semantic_pass": None,
        "semantic_equivalence_assessed": False,
        "official_pass": None,
        "toolchain": None,
        "docker_returncode": None,
    }


def run_one(
    probe: dict[str, Any],
    *,
    image: str,
    timeout_seconds: int,
    root: Path = ROOT,
) -> dict[str, Any]:
    package = root / probe["package_path"]
    source = (root / probe["source_path"]).read_bytes()
    candidate, rename = verified_header_rename(source, probe["module_name"])
    config_path = package / probe["config_local_path"]
    config_bytes = config_path.read_bytes()
    if sha256(config_bytes) != probe["config_sha256"]:
        raise ValueError(f"config hash mismatch for {probe['task_id']}")
    finite_config = constants_only(config_bytes.decode("utf-8"))

    with tempfile.TemporaryDirectory(prefix="gold-probe-task-") as task_tmp_name:
        with tempfile.TemporaryDirectory(
            prefix="gold-probe-candidate-"
        ) as candidate_tmp_name:
            task_tmp = Path(task_tmp_name)
            candidate_tmp = Path(candidate_tmp_name)
            shutil.copytree(package, task_tmp, dirs_exist_ok=True)
            contract_path = task_tmp / "__gold_probe_contract.yaml"
            finite_path = task_tmp / "__gold_probe_constants.cfg"
            contract_path.write_text(
                yaml.safe_dump(semantic_contract(probe), sort_keys=False),
                encoding="utf-8",
            )
            finite_path.write_text(
                finite_config + ("\n" if finite_config else ""),
                encoding="utf-8",
            )
            (candidate_tmp / "Solution.tla").write_bytes(candidate)
            command = [
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "--cpus",
                "8",
                "--memory",
                "16g",
                "-v",
                f"{task_tmp}:/task:ro",
                "-v",
                f"{candidate_tmp}:/candidate:ro",
                image,
                "evaluate-task-semantics",
                "/task/task.yaml",
                "/candidate",
                "/task/__gold_probe_contract.yaml",
                "/task/__gold_probe_constants.cfg",
                "--root",
                "/task",
                "--timeout-seconds",
                str(timeout_seconds),
            ]
            try:
                process = subprocess.run(
                    command,
                    cwd=root,
                    text=True,
                    capture_output=True,
                    timeout=2 * timeout_seconds + 30,
                    check=False,
                )
                try:
                    payload = json.loads(process.stdout)
                except json.JSONDecodeError:
                    payload = None
                classification, error = classify_result(
                    returncode=process.returncode,
                    payload=payload,
                    stderr=process.stderr,
                )
            except subprocess.TimeoutExpired as exc:
                process = None
                payload = None
                classification = "timeout"
                error = f"outer process exceeded {2 * timeout_seconds + 30}s"

    directions: dict[str, Any] = {}
    if payload is not None:
        for name, gate in payload.get("gates", {}).items():
            tlc = gate.get("tlc") or {}
            direction = {
                "verdict": tlc.get("verdict"),
                "states_generated": tlc.get("states_found"),
                "distinct_states": tlc.get("distinct_states"),
                "duration_seconds": tlc.get("duration_seconds"),
                "depth": _parse_depth(tlc.get("stdout_tail", "")),
            }
            if tlc.get("verdict") != "pass":
                sany = gate.get("sany") or {}
                direction["diagnostic"] = {
                    "sany_exit_code": sany.get("exit_code"),
                    "sany_stderr_tail": sany.get("stderr_tail", "")[-2000:],
                    "sany_stdout_tail": sany.get("stdout_tail", "")[-2000:],
                    "tlc_exit_code": tlc.get("exit_code"),
                    "tlc_stderr_tail": tlc.get("stderr_tail", "")[-2000:],
                    "tlc_stdout_tail": tlc.get("stdout_tail", "")[-2000:],
                }
            directions[name] = direction
    return {
        **probe,
        "selection_rank": None,
        "classification": classification,
        "error": error,
        "header_rename": rename,
        "scope": {
            "source_config_local_path": probe["config_local_path"],
            "source_config_upstream_path": probe["config_upstream_path"],
            "source_config_sha256": probe["config_sha256"],
            "constants_only": finite_config,
            "constants_only_sha256": sha256(finite_config.encode("utf-8")),
        },
        "directions": directions,
        "semantic_pass": payload.get("semantic_pass") if payload else None,
        "semantic_equivalence_assessed": (
            payload.get("semantic_equivalence_assessed") if payload else None
        ),
        "official_pass": None,
        "toolchain": payload.get("toolchain") if payload else None,
        "docker_returncode": process.returncode if process is not None else None,
    }


def _parse_depth(output: str) -> int | None:
    match = re.search(r"depth of the complete state graph search is (\d+)", output)
    return int(match.group(1)) if match else None


def report_task_ids(path: Path) -> list[str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [task["task_id"] for task in payload["tasks"]]


def _exclude_report_metadata(
    paths: Sequence[Path],
    *,
    root: Path = ROOT,
) -> tuple[list[dict[str, str]], set[str]]:
    """Return ordered path/hash evidence and the deterministic task-ID union."""

    metadata: list[dict[str, str]] = []
    excluded_ids: set[str] = set()
    resolved_paths: set[Path] = set()
    for raw_path in paths:
        path = raw_path if raw_path.is_absolute() else root / raw_path
        if path.is_symlink():
            raise ValueError(f"exclude report must not be a symlink: {raw_path}")
        path = path.resolve()
        try:
            relative = path.relative_to(root)
        except ValueError as exc:
            raise ValueError(
                f"exclude report must be inside the repository: {raw_path}"
            ) from exc
        if path in resolved_paths:
            raise ValueError(f"duplicate exclude report: {relative.as_posix()}")
        resolved_paths.add(path)
        if not path.is_file():
            raise ValueError(
                f"exclude report must be a regular file: {relative.as_posix()}"
            )
        content = path.read_bytes()
        payload = json.loads(content)
        tasks = payload.get("tasks") if isinstance(payload, dict) else None
        if not isinstance(tasks, list):
            raise ValueError(
                f"exclude report tasks must be a list: {relative.as_posix()}"
            )
        task_ids = [
            task.get("task_id") if isinstance(task, dict) else None
            for task in tasks
        ]
        if (
            any(not isinstance(task_id, str) for task_id in task_ids)
            or len(task_ids) != len(set(task_ids))
        ):
            raise ValueError(
                f"exclude report task IDs must be unique strings: "
                f"{relative.as_posix()}"
            )
        excluded_ids.update(task_ids)
        metadata.append(
            {
                "path": relative.as_posix(),
                "sha256": sha256(content),
            }
        )
    return metadata, excluded_ids


def _validate_selection_exclusions(
    selection: dict[str, Any],
    *,
    root: Path = ROOT,
) -> None:
    """Validate legacy or multi-report exclusion evidence against exact files."""

    legacy_path = selection.get("exclude_report")
    legacy_hash = selection.get("exclude_report_sha256")
    multi_present = "exclude_reports" in selection
    frozen_input = selection.get("frozen_input")
    if frozen_input is not None and (legacy_path is not None or multi_present):
        raise ValueError("exclude reports and frozen input are mutually exclusive")
    if frozen_input is not None:
        frozen_hash = selection.get("frozen_input_sha256")
        if not isinstance(frozen_input, str) or not isinstance(frozen_hash, str):
            raise ValueError("frozen input path/hash must both be strings")
        frozen_path = (root / frozen_input).resolve()
        if frozen_path.is_symlink() or not frozen_path.is_file():
            raise ValueError("frozen input must be a regular repository file")
        try:
            frozen_path.relative_to(root.resolve())
        except ValueError as error:
            raise ValueError("frozen input escapes repository root") from error
        if sha256(frozen_path.read_bytes()) != frozen_hash:
            raise ValueError("frozen input path/hash metadata drift")

    if multi_present:
        if legacy_path is not None or legacy_hash is not None:
            raise ValueError(
                "multi-report selection must not also declare legacy exclusion"
            )
        raw_metadata = selection["exclude_reports"]
        if not isinstance(raw_metadata, list) or not raw_metadata:
            raise ValueError("exclude_reports must be a nonempty ordered list")
        paths: list[Path] = []
        expected_metadata: list[dict[str, str]] = []
        for item in raw_metadata:
            if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
                raise ValueError(
                    "each exclude_reports item must contain path and sha256"
                )
            if not isinstance(item["path"], str) or not isinstance(
                item["sha256"], str
            ):
                raise ValueError("exclude_reports path/hash must be strings")
            paths.append(Path(item["path"]))
            expected_metadata.append(item)
        actual_metadata, excluded_ids = _exclude_report_metadata(
            paths,
            root=root,
        )
        if actual_metadata != expected_metadata:
            raise ValueError("exclude_reports path/hash metadata drift")
    elif legacy_path is not None or legacy_hash is not None:
        if not isinstance(legacy_path, str) or not isinstance(legacy_hash, str):
            raise ValueError(
                "legacy exclude_report path/hash must both be strings"
            )
        actual_metadata, excluded_ids = _exclude_report_metadata(
            [Path(legacy_path)],
            root=root,
        )
        if actual_metadata[0] != {
            "path": legacy_path,
            "sha256": legacy_hash,
        }:
            raise ValueError("legacy exclude_report path/hash metadata drift")
    else:
        excluded_ids = set()

    recorded_ids = selection.get("excluded_task_ids")
    if recorded_ids is not None and recorded_ids != sorted(excluded_ids):
        raise ValueError("excluded_task_ids differ from exclusion report union")


def frozen_probe_inputs(
    path: Path,
    task_ids: Sequence[str] | None = None,
) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    keys = {
        "task_id",
        "domain",
        "manifest_path",
        "package_path",
        "source_path",
        "source_bytes",
        "source_sha256",
        "module_name",
        "constants",
        "variables",
        "config_local_path",
        "config_upstream_path",
        "config_sha256",
    }
    tasks = payload["tasks"]
    available_ids = [task["task_id"] for task in tasks]
    if len(available_ids) != len(set(available_ids)):
        raise ValueError("frozen input task IDs must be unique")
    if task_ids is not None:
        requested = list(task_ids)
        if (
            not requested
            or any(not isinstance(task_id, str) or not task_id for task_id in requested)
            or len(requested) != len(set(requested))
        ):
            raise ValueError("frozen task IDs must be unique nonempty strings")
        missing = sorted(set(requested) - set(available_ids))
        if missing:
            raise ValueError(
                "frozen task IDs are absent from input: " + ", ".join(missing)
            )
        requested_set = set(requested)
        tasks = [task for task in tasks if task["task_id"] in requested_set]
    optional_keys = {
        "init_next_operator_evidence",
        "operator_export_candidate_rank",
        "oracle_init_operator_path",
        "oracle_next_operator_path",
        "candidate_init_operator_path",
        "candidate_next_operator_path",
    }
    frozen = [
        {
            **{key: task[key] for key in keys},
            **{
                key: task[key]
                for key in optional_keys
                if key in task
            },
        }
        for task in tasks
    ]
    for probe in frozen:
        evidence = probe.get("init_next_operator_evidence")
        if (
            isinstance(evidence, dict)
            and evidence.get("mode") == SANY_OPERATOR_EXPORT_MODE
            and "module_closure" in evidence
        ):
            state_variables = infer_exported_state_variables(probe)
            probe["variables"] = state_variables["names"]
            probe["init_next_operator_evidence"] = {
                **evidence,
                "state_variables": state_variables,
            }
    return frozen


def validate_audited_timeout_retry_input(
    path: Path,
    task_ids: Sequence[str] | None = None,
) -> None:
    """Require an exact frozen timeout result with clean SANY in both directions."""

    payload = json.loads(path.read_text(encoding="utf-8"))
    tasks = payload.get("tasks")
    if not isinstance(tasks, list):
        raise ValueError("audited timeout retry input tasks must be a list")
    selected = tasks
    if task_ids is not None:
        requested = list(task_ids)
        requested_set = set(requested)
        selected = [
            task
            for task in tasks
            if isinstance(task, dict) and task.get("task_id") in requested_set
        ]
        if len(selected) != len(requested):
            raise ValueError("audited timeout retry task subset differs")
    if not selected:
        raise ValueError("audited timeout retry input must select at least one task")
    for task in selected:
        task_id = task.get("task_id", "<unknown>")
        if task.get("classification") != "timeout":
            raise ValueError(
                f"{task_id} audited timeout retry requires a frozen timeout"
            )
        directions = task.get("directions")
        if not isinstance(directions, dict) or set(directions) != {
            "candidate_behavior_in_oracle",
            "oracle_behavior_in_candidate",
        }:
            raise ValueError(
                f"{task_id} audited timeout retry requires both frozen directions"
            )
        for direction_name, direction in directions.items():
            if not isinstance(direction, dict):
                raise ValueError(
                    f"{task_id} {direction_name} is not a SANY-clean timeout"
                )
            diagnostic = (
                direction.get("diagnostic")
            )
            if (
                direction.get("verdict") != "timeout"
                or not isinstance(diagnostic, dict)
                or diagnostic.get("sany_exit_code") != 0
            ):
                raise ValueError(
                    f"{task_id} {direction_name} is not a SANY-clean timeout"
                )


def build_report(
    *,
    image: str,
    timeout_seconds: int,
    exclude_report: Path | None = None,
    exclude_reports: Sequence[Path] | None = None,
    frozen_input: Path | None = None,
    frozen_task_ids: Sequence[str] | None = None,
    probe_version: str = "declared-surface-smallest10-v1",
    audited_nullary_self_override_retry: bool = False,
    audited_nullary_model_value_override_retry: bool = False,
    audited_config_binding_retry: bool = False,
    audited_configured_spec_alias_retry: bool = False,
    audited_exact_config_semantics: bool = False,
    sany_operator_export_preflight: bool = False,
    all_parser_supported_surfaces: bool = False,
    operator_export_rank_limit: int = SANY_OPERATOR_EXPORT_RANK_LIMIT,
    probe_count: int = PROBE_COUNT,
    audited_timeout_retry: bool = False,
    explicit_task_ids: Sequence[str] | None = None,
) -> dict[str, Any]:
    if timeout_seconds < 1 or timeout_seconds > MAX_AUDITED_TIMEOUT_RETRY_SECONDS:
        raise ValueError("timeout_seconds must be between 1 and 120")
    if audited_timeout_retry:
        if timeout_seconds <= TIMEOUT_SECONDS:
            raise ValueError(
                "audited timeout retry requires more than the default 60 seconds"
            )
        if frozen_input is None:
            raise ValueError("audited timeout retry requires a frozen input report")
        validate_audited_timeout_retry_input(frozen_input, frozen_task_ids)
    elif timeout_seconds > TIMEOUT_SECONDS:
        raise ValueError(
            "timeouts above 60 seconds require explicit audited timeout retry"
        )
    if probe_count < 1 or probe_count > PROBE_COUNT:
        raise ValueError(f"probe_count must be between 1 and {PROBE_COUNT}")
    if explicit_task_ids is not None:
        requested = list(explicit_task_ids)
        if (
            not requested
            or any(not isinstance(task_id, str) or not task_id for task_id in requested)
            or len(requested) != len(set(requested))
        ):
            raise ValueError("explicit task IDs must be unique nonempty strings")
        if len(requested) != probe_count:
            raise ValueError("explicit task ID count differs from probe_count")
    retry_modes = (
        audited_nullary_self_override_retry,
        audited_nullary_model_value_override_retry,
        audited_config_binding_retry,
    )
    if sum(retry_modes) > 1:
        raise ValueError("audited retry modes are mutually exclusive")
    if sany_operator_export_preflight and audited_configured_spec_alias_retry:
        raise ValueError(
            "SANY operator-export and configured-spec alias preflights are "
            "mutually exclusive"
        )
    if audited_exact_config_semantics and not audited_configured_spec_alias_retry:
        raise ValueError(
            "exact config semantics require configured-spec alias retry"
        )
    if all_parser_supported_surfaces and not sany_operator_export_preflight:
        raise ValueError(
            "all parser-supported surfaces require SANY operator-export preflight"
        )
    if all_parser_supported_surfaces and frozen_input is not None:
        raise ValueError(
            "all parser-supported surface selection is a live SANY preflight"
        )
    if exclude_report is not None and exclude_reports is not None:
        raise ValueError(
            "exclude_report and exclude_reports cannot be used together"
        )
    if exclude_reports is not None and not exclude_reports:
        raise ValueError("exclude_reports must not be empty")
    requested_exclusions = (
        list(exclude_reports)
        if exclude_reports is not None
        else ([exclude_report] if exclude_report is not None else [])
    )
    if explicit_task_ids is not None and (
        frozen_input is not None or requested_exclusions
    ):
        raise ValueError(
            "explicit task IDs are mutually exclusive with frozen/excluded reports"
        )
    if requested_exclusions and frozen_input is not None:
        raise ValueError("--exclude-report and --frozen-input are mutually exclusive")
    if frozen_task_ids is not None and frozen_input is None:
        raise ValueError("frozen task IDs require --frozen-input")
    if sany_operator_export_preflight and frozen_input is not None:
        raise ValueError(
            "SANY operator-export preflight is a live selector, not a frozen retry"
        )
    exclusion_metadata, exclude_ids = _exclude_report_metadata(
        requested_exclusions,
        root=ROOT,
    )
    if frozen_input is not None:
        probes = frozen_probe_inputs(frozen_input, frozen_task_ids)
        excluded: list[dict[str, Any]] = []
        if len(probes) != probe_count:
            raise ValueError(
                "frozen input task count differs from requested probe_count"
            )
    else:
        probes, excluded = select_probes(
            count=probe_count,
            exclude_task_ids=exclude_ids,
            sany_operator_export_preflight=sany_operator_export_preflight,
            all_parser_supported_surfaces=all_parser_supported_surfaces,
            configured_spec_alias_preflight=(
                audited_configured_spec_alias_retry
            ),
            include_task_ids=(
                set(explicit_task_ids) if explicit_task_ids is not None else None
            ),
            operator_export_rank_limit=operator_export_rank_limit,
        )
        if len(probes) != probe_count:
            raise ValueError(
                f"only {len(probes)} eligible probes remain; request that "
                "count explicitly with --probe-count"
            )
    results = []
    for rank, probe in enumerate(probes, start=1):
        if audited_configured_spec_alias_retry:
            try:
                aliases, evidence = infer_audited_configured_spec_aliases(
                    probe,
                    include_configured_semantics=audited_exact_config_semantics,
                )
                if (
                    evidence["specification_definition"].get("mode")
                    == EXPORTED_CONFIGURED_SPEC_MODE
                ):
                    state_variables = infer_exported_state_variables(probe)
                    probe = {
                        **probe,
                        "variables": state_variables["names"],
                    }
                    evidence = {
                        **evidence,
                        "state_variables": state_variables,
                    }
                probe = {
                    **probe,
                    **aliases,
                    # The diagnostic candidate is the same immutable source with
                    # a header-only rename. Preserve that exact operator API for
                    # identity probing; promotion deliberately keeps candidates
                    # on the benchmark's Init/Next API.
                    "candidate_init_operator_path": aliases[
                        "oracle_init_operator_path"
                    ],
                    "candidate_next_operator_path": aliases[
                        "oracle_next_operator_path"
                    ],
                    "candidate_state_constraints": aliases.get(
                        "oracle_state_constraints", []
                    ),
                    "candidate_action_constraints": aliases.get(
                        "oracle_action_constraints", []
                    ),
                    "configured_spec_alias_evidence": evidence,
                }
            except ValueError as error:
                result = exact_config_setup_failure_record(probe, error)
                result["selection_rank"] = rank
                results.append(result)
                continue
        try:
            if audited_nullary_self_override_retry:
                overrides, evidence = infer_audited_nullary_self_overrides(probe)
                probe = {
                    **probe,
                    "nullary_operator_overrides": overrides,
                    "nullary_operator_override_evidence": evidence,
                }
            elif audited_nullary_model_value_override_retry:
                overrides, evidence = infer_audited_nullary_model_value_overrides(
                    probe
                )
                probe = {
                    **probe,
                    "nullary_operator_overrides": overrides,
                    "nullary_operator_override_evidence": evidence,
                }
            elif audited_config_binding_retry:
                bindings, evidence = infer_audited_config_bindings(
                    probe,
                    configured_behavior_substitutions=probe.get(
                        "configured_behavior_substitutions", {}
                    ),
                )
                probe = {
                    **probe,
                    **bindings,
                    "config_binding_evidence": evidence,
                }
        except ValueError as error:
            if not audited_exact_config_semantics:
                raise
            result = exact_config_setup_failure_record(probe, error)
            result["selection_rank"] = rank
            results.append(result)
            continue
        result = run_one(
            probe,
            image=image,
            timeout_seconds=timeout_seconds,
        )
        result["selection_rank"] = rank
        results.append(result)
    counts: dict[str, int] = {}
    for result in results:
        key = result["classification"]
        counts[key] = counts.get(key, 0) + 1
    selection: dict[str, Any] = {
        "audit_path": AUDIT.relative_to(ROOT).as_posix(),
        "audit_sha256": sha256(AUDIT.read_bytes()),
        "classification": (
            None
            if all_parser_supported_surfaces or explicit_task_ids is not None
            else CLASSIFICATION
        ),
        "requires_semantic_contract_absent": True,
        "surface_selection_policy": (
            ALL_PARSER_SUPPORTED_SURFACES_MODE
            if all_parser_supported_surfaces
            else (
                EXPLICIT_PARSER_SUPPORTED_SURFACE_MODE
                if explicit_task_ids is not None
                else "high_confidence_declared_surface_only"
            )
        ),
        "order": ["source_bytes", "task_id"],
        "count": probe_count,
        "requires_verified_init_next": True,
        "init_next_resolution_policy": (
            SANY_OPERATOR_EXPORT_MODE
            if sany_operator_export_preflight
            else (
                CONFIGURED_SPEC_ALIAS_MODE
                if audited_configured_spec_alias_retry
                else "textual_root_definitions_only"
            )
        ),
        "operator_export_candidate_rank_limit": (
            operator_export_rank_limit
            if sany_operator_export_preflight
            else None
        ),
        "requires_verified_header_only_rename": True,
        "requires_imported_config": True,
        "exclude_report": (
            exclusion_metadata[0]["path"]
            if exclude_report is not None
            else None
        ),
        "exclude_report_sha256": (
            exclusion_metadata[0]["sha256"]
            if exclude_report is not None
            else None
        ),
        "excluded_task_ids": sorted(exclude_ids),
        "frozen_input": (
            frozen_input.relative_to(ROOT).as_posix()
            if frozen_input is not None
            else None
        ),
        "frozen_input_sha256": (
            sha256(frozen_input.read_bytes())
            if frozen_input is not None
            else None
        ),
        "frozen_task_ids": (
            [probe["task_id"] for probe in probes]
            if frozen_input is not None and frozen_task_ids is not None
            else None
        ),
        "explicit_task_ids": (
            sorted(explicit_task_ids) if explicit_task_ids is not None else None
        ),
    }
    if exclude_reports is not None:
        selection["exclude_reports"] = exclusion_metadata
    return {
        "schema_version": "1.0",
        "probe_version": probe_version,
        "generated_at": date.today().isoformat(),
        "diagnostic_only": True,
        "official_pass": None,
        "selection": selection,
        "execution": {
            "sequential": True,
            "network": "none",
            "docker_image": image,
            "timeout_seconds_per_direction": timeout_seconds,
            "audited_timeout_retry": audited_timeout_retry,
            "timeout_retry_policy": (
                AUDITED_TIMEOUT_RETRY_MODE
                if audited_timeout_retry
                else "disabled"
            ),
            "audited_nullary_self_override_retry": (
                audited_nullary_self_override_retry
            ),
            "nullary_operator_override_policy": (
                NULLARY_OVERRIDE_RETRY_MODE
                if audited_nullary_self_override_retry
                else (
                    NULLARY_MODEL_VALUE_OVERRIDE_RETRY_MODE
                    if audited_nullary_model_value_override_retry
                    else "disabled"
                )
            ),
            "audited_nullary_model_value_override_retry": (
                audited_nullary_model_value_override_retry
            ),
            "audited_config_binding_retry": audited_config_binding_retry,
            "config_binding_policy": (
                CONFIG_BINDING_RETRY_MODE
                if audited_config_binding_retry
                else "disabled"
            ),
            "audited_configured_spec_alias_retry": (
                audited_configured_spec_alias_retry
            ),
            "audited_exact_config_semantics": audited_exact_config_semantics,
            "configured_spec_alias_policy": (
                CONFIGURED_SPEC_ALIAS_MODE
                if audited_configured_spec_alias_retry
                else "disabled"
            ),
            "sany_operator_export_preflight": sany_operator_export_preflight,
            "all_parser_supported_surfaces": all_parser_supported_surfaces,
            "sany_operator_export_policy": (
                SANY_OPERATOR_EXPORT_MODE
                if sany_operator_export_preflight
                else "disabled"
            ),
        },
        "summary": {"tasks": len(results), "by_classification": counts},
        "eligible_exclusions_before_cutoff": [
            item
            for item in excluded
            if item["source_bytes"]
            <= max(result["source_bytes"] for result in results)
        ],
        "tasks": results,
    }


def _validate_init_next_operator_evidence(
    task: dict[str, Any],
    evidence: dict[str, Any],
    *,
    preflight_enabled: bool,
    root: Path = ROOT,
) -> None:
    mode = evidence.get("mode")
    source = (root / task["source_path"]).read_bytes()
    expected_root = {
        "module": task["module_name"],
        "source_path": task["source_path"],
        "source_sha256": task["source_sha256"],
    }
    if evidence.get("root") != expected_root or sha256(source) != task[
        "source_sha256"
    ]:
        raise ValueError(f"{task['task_id']} init/next root evidence drift")
    if mode == "textual_root_definitions_v1":
        if evidence.get("operators") != {"init": "Init", "next": "Next"}:
            raise ValueError(f"{task['task_id']} textual operator evidence drift")
        if not has_init_next(source):
            raise ValueError(f"{task['task_id']} textual Init/Next disappeared")
        return
    if mode != SANY_OPERATOR_EXPORT_MODE:
        raise ValueError(f"{task['task_id']} unknown Init/Next evidence mode")
    if not preflight_enabled:
        raise ValueError(
            f"{task['task_id']} SANY export evidence requires explicit preflight"
        )
    expected_inventory = _imported_module_inventory(task, root=root)
    if evidence.get("module_closure") != expected_inventory:
        raise ValueError(f"{task['task_id']} operator-export closure drift")
    expected_state_variables = infer_exported_state_variables(
        task,
        root=root,
        inventory=expected_inventory,
    )
    recorded_state_variables = evidence.get("state_variables")
    if recorded_state_variables is not None:
        if recorded_state_variables != expected_state_variables:
            raise ValueError(f"{task['task_id']} exported-state evidence drift")
        if task.get("variables") != expected_state_variables["names"]:
            raise ValueError(f"{task['task_id']} exported state vector differs")
    manifest_path = root / task["manifest_path"]
    if evidence.get("manifest") != {
        "path": task["manifest_path"],
        "sha256": sha256(manifest_path.read_bytes()),
    }:
        raise ValueError(f"{task['task_id']} operator-export manifest drift")
    config_evidence = evidence.get("configuration")
    if config_evidence is None:
        init_operator, next_operator = "Init", "Next"
    else:
        configured = _configured_init_next_exports(task, root=root)
        if configured is None:
            raise ValueError(
                f"{task['task_id']} configured operator evidence disappeared"
            )
        init_operator, next_operator, expected_config_evidence = configured
        if config_evidence != expected_config_evidence:
            raise ValueError(
                f"{task['task_id']} configured operator evidence drift"
            )
    wrapper = _render_operator_export_preflight(
        task["module_name"], init_operator, next_operator
    ).encode("utf-8")
    if evidence.get("preflight_module") != {
        "module": SANY_OPERATOR_EXPORT_MODULE,
        "sha256": sha256(wrapper),
    }:
        raise ValueError(f"{task['task_id']} operator-export query drift")
    if evidence.get("operators") != {
        "init": {
            "name": init_operator,
            "preflight_reference": init_operator,
            "export_alias": "ExportedInit",
        },
        "next": {
            "name": next_operator,
            "preflight_reference": next_operator,
            "export_alias": "ExportedNext",
        },
    }:
        raise ValueError(f"{task['task_id']} operator-export references drift")
    result = evidence.get("result", {})
    if evidence.get("passed") is not True or result.get("exit_code") != 0:
        raise ValueError(f"{task['task_id']} operator-export preflight did not pass")
    if result.get("timed_out") is not False:
        raise ValueError(f"{task['task_id']} operator-export preflight timed out")
    for name in ("stdout_sha256", "stderr_sha256"):
        if not re.fullmatch(r"[0-9a-f]{64}", str(result.get(name, ""))):
            raise ValueError(f"{task['task_id']} invalid {name} evidence")
    jar = root / "tools" / "tla2tools.jar"
    toolchain = evidence.get("toolchain", {})
    if toolchain != {
        "jar_sha256": sha256(jar.read_bytes()),
        "sany_class": "tla2sany.SANY",
    }:
        raise ValueError(f"{task['task_id']} SANY toolchain evidence drift")


def _validate_surface_selection_evidence(
    report: dict[str, Any], *, root: Path = ROOT
) -> None:
    """Validate the explicit broad-surface selector against the audit and manifests."""

    execution = report["execution"]
    selection = report["selection"]
    enabled = execution.get("all_parser_supported_surfaces", False)
    if enabled not in {True, False}:
        raise ValueError("all-parser-supported surface flag must be boolean")
    explicit = selection.get("explicit_task_ids") is not None
    expected_policy = (
        ALL_PARSER_SUPPORTED_SURFACES_MODE
        if enabled
        else (
            EXPLICIT_PARSER_SUPPORTED_SURFACE_MODE
            if explicit
            else "high_confidence_declared_surface_only"
        )
    )
    if selection.get(
        "surface_selection_policy", "high_confidence_declared_surface_only"
    ) != expected_policy:
        raise ValueError("surface selection policy differs")
    if enabled:
        if execution.get("sany_operator_export_preflight") is not True:
            raise ValueError(
                "all parser-supported surfaces require SANY export preflight"
            )
        if selection.get("classification", "missing") is not None:
            raise ValueError(
                "broad surface selection must not claim one classification"
            )
    elif explicit:
        if selection.get("classification", "missing") is not None:
            raise ValueError("explicit surface selection must not claim one classification")
    elif selection.get("classification") != CLASSIFICATION:
        raise ValueError("default surface selection classification differs")

    audit_path = root / selection["audit_path"]
    audit = load_yaml(audit_path)
    records = {record["task_id"]: record for record in audit["tasks"]}
    for task in report["tasks"]:
        evidence = task.get("surface_audit_evidence")
        if not enabled and not explicit:
            if evidence is not None:
                raise ValueError(
                    f"{task['task_id']} broad surface evidence requires opt-in"
                )
            continue
        record = records.get(task["task_id"])
        if record is None:
            raise ValueError(f"{task['task_id']} is absent from surface audit")
        expected = {
            "mode": (
                ALL_PARSER_SUPPORTED_SURFACES_MODE
                if enabled
                else EXPLICIT_PARSER_SUPPORTED_SURFACE_MODE
            ),
            "classification": record["classification"],
            "parser": record["parser"],
            "semantic_contract_present": False,
        }
        if evidence != expected:
            raise ValueError(f"{task['task_id']} surface audit evidence drift")
        if record["parser"].get("supported") is not True:
            raise ValueError(f"{task['task_id']} parser is not supported")
        if record["classification"] == "unsupported_parser_case":
            raise ValueError(
                f"{task['task_id']} unsupported parser classification"
            )
        manifest = load_yaml(root / task["manifest_path"])
        configs = imported_configs(manifest)
        exact_config = {
            "local_path": task["config_local_path"],
            "upstream_path": task["config_upstream_path"],
            "sha256": task["config_sha256"],
        }
        if not any(
            all(config.get(key) == value for key, value in exact_config.items())
            for config in configs
        ):
            raise ValueError(f"{task['task_id']} lacks exact imported config evidence")


def validate_report(report: dict[str, Any]) -> None:
    tasks = report["tasks"]
    actual_ids = [task["task_id"] for task in tasks]
    probe_count = report["selection"].get("count")
    if (
        not isinstance(probe_count, int)
        or isinstance(probe_count, bool)
        or probe_count < 1
        or probe_count > PROBE_COUNT
    ):
        raise ValueError(f"probe count must be between 1 and {PROBE_COUNT}")
    if len(tasks) != probe_count or len(actual_ids) != len(set(actual_ids)):
        raise ValueError(
            "frozen report task count must match its unique-task selection"
        )
    ordering = [(task["source_bytes"], task["task_id"]) for task in tasks]
    if ordering != sorted(ordering):
        raise ValueError("frozen report tasks are not in declared selection order")
    if report.get("official_pass", "missing") is not None:
        raise ValueError("report must preserve official_pass=null")
    timeout_seconds = report["execution"]["timeout_seconds_per_direction"]
    if (
        not isinstance(timeout_seconds, int)
        or isinstance(timeout_seconds, bool)
        or timeout_seconds < 1
        or timeout_seconds > MAX_AUDITED_TIMEOUT_RETRY_SECONDS
    ):
        raise ValueError("probe timeout must be between 1 and 120 seconds")
    timeout_retry_enabled = report["execution"].get(
        "audited_timeout_retry", False
    )
    if timeout_retry_enabled not in {True, False}:
        raise ValueError("audited timeout retry flag must be boolean")
    expected_timeout_retry_policy = (
        AUDITED_TIMEOUT_RETRY_MODE if timeout_retry_enabled else "disabled"
    )
    if report["execution"].get(
        "timeout_retry_policy", "disabled"
    ) != expected_timeout_retry_policy:
        raise ValueError("audited timeout retry policy differs")
    if timeout_retry_enabled:
        if timeout_seconds <= TIMEOUT_SECONDS:
            raise ValueError(
                "audited timeout retry requires more than the default 60 seconds"
            )
        frozen_input = report["selection"].get("frozen_input")
        if not isinstance(frozen_input, str):
            raise ValueError(
                "audited timeout retry requires a frozen input report"
            )
    elif timeout_seconds > TIMEOUT_SECONDS:
        raise ValueError(
            "timeouts above 60 seconds require explicit audited timeout retry"
        )
    retry_enabled = report["execution"].get(
        "audited_nullary_self_override_retry", False
    )
    if retry_enabled not in {True, False}:
        raise ValueError("audited nullary retry flag must be boolean")
    retry_policy = report["execution"].get(
        "nullary_operator_override_policy",
        "disabled",
    )
    model_value_retry_enabled = report["execution"].get(
        "audited_nullary_model_value_override_retry", False
    )
    if model_value_retry_enabled not in {True, False}:
        raise ValueError("audited nullary model-value retry flag must be boolean")
    expected_policy = (
        NULLARY_OVERRIDE_RETRY_MODE
        if retry_enabled
        else (
            NULLARY_MODEL_VALUE_OVERRIDE_RETRY_MODE
            if model_value_retry_enabled
            else "disabled"
        )
    )
    if retry_policy != expected_policy:
        raise ValueError("audited nullary retry policy differs")
    config_retry_enabled = report["execution"].get(
        "audited_config_binding_retry", False
    )
    if config_retry_enabled not in {True, False}:
        raise ValueError("audited config-binding retry flag must be boolean")
    if sum((retry_enabled, model_value_retry_enabled, config_retry_enabled)) > 1:
        raise ValueError("audited retry modes must be mutually exclusive")
    config_retry_policy = report["execution"].get(
        "config_binding_policy", "disabled"
    )
    expected_config_policy = (
        CONFIG_BINDING_RETRY_MODE if config_retry_enabled else "disabled"
    )
    if config_retry_policy != expected_config_policy:
        raise ValueError("audited config-binding retry policy differs")
    alias_retry_enabled = report["execution"].get(
        "audited_configured_spec_alias_retry", False
    )
    if alias_retry_enabled not in {True, False}:
        raise ValueError("configured-SPECIFICATION alias retry flag must be boolean")
    expected_alias_policy = (
        CONFIGURED_SPEC_ALIAS_MODE if alias_retry_enabled else "disabled"
    )
    if report["execution"].get(
        "configured_spec_alias_policy", "disabled"
    ) != expected_alias_policy:
        raise ValueError("configured-SPECIFICATION alias retry policy differs")
    exact_config_semantics = report["execution"].get(
        "audited_exact_config_semantics", False
    )
    if exact_config_semantics not in {True, False}:
        raise ValueError("exact config semantics flag must be boolean")
    if exact_config_semantics and not alias_retry_enabled:
        raise ValueError(
            "exact config semantics require configured-spec alias retry"
        )
    export_preflight_enabled = report["execution"].get(
        "sany_operator_export_preflight", False
    )
    if export_preflight_enabled not in {True, False}:
        raise ValueError("SANY operator-export preflight flag must be boolean")
    if export_preflight_enabled and alias_retry_enabled:
        raise ValueError(
            "SANY operator-export and configured-spec alias preflights are "
            "mutually exclusive"
        )
    export_policy = report["execution"].get(
        "sany_operator_export_policy", "disabled"
    )
    expected_export_policy = (
        SANY_OPERATOR_EXPORT_MODE if export_preflight_enabled else "disabled"
    )
    if export_policy != expected_export_policy:
        raise ValueError("SANY operator-export preflight policy differs")
    _validate_surface_selection_evidence(report)
    selection_policy = report["selection"].get(
        "init_next_resolution_policy", "textual_root_definitions_only"
    )
    expected_selection_policy = (
        SANY_OPERATOR_EXPORT_MODE
        if export_preflight_enabled
        else (
            CONFIGURED_SPEC_ALIAS_MODE
            if alias_retry_enabled
            else "textual_root_definitions_only"
        )
    )
    if selection_policy != expected_selection_policy:
        raise ValueError("Init/Next resolution policy differs")
    rank_limit = report["selection"].get("operator_export_candidate_rank_limit")
    if export_preflight_enabled:
        if (
            not isinstance(rank_limit, int)
            or isinstance(rank_limit, bool)
            or rank_limit < 1
        ):
            raise ValueError("operator-export candidate rank limit must be positive")
    elif rank_limit is not None:
        raise ValueError("disabled operator-export preflight must not set rank limit")
    _validate_selection_exclusions(report["selection"], root=ROOT)
    frozen_task_ids = report["selection"].get("frozen_task_ids")
    if frozen_task_ids is not None and actual_ids != frozen_task_ids:
        raise ValueError("frozen task subset differs from report task order")
    if timeout_retry_enabled:
        validate_audited_timeout_retry_input(
            ROOT / report["selection"]["frozen_input"],
            frozen_task_ids,
        )
    explicit_task_ids = report["selection"].get("explicit_task_ids")
    if explicit_task_ids is not None:
        if (
            not isinstance(explicit_task_ids, list)
            or explicit_task_ids != sorted(explicit_task_ids)
            or len(explicit_task_ids) != len(set(explicit_task_ids))
            or set(actual_ids) != set(explicit_task_ids)
        ):
            raise ValueError("explicit task selection differs from report tasks")
        if report["selection"].get("frozen_input") is not None:
            raise ValueError("explicit task selection cannot use frozen input")
        if report["selection"].get("excluded_task_ids"):
            raise ValueError("explicit task selection cannot use exclusions")
    for task in report["tasks"]:
        if task.get("official_pass", "missing") is not None:
            raise ValueError(f"{task['task_id']} official_pass must be null")
        if task["source_sha256"] != sha256(
            (ROOT / task["source_path"]).read_bytes()
        ):
            raise ValueError(f"{task['task_id']} source drift")
        if not task["header_rename"]["reversible_header_only"]:
            raise ValueError(f"{task['task_id']} rename was not verified")
        if task.get("classification") == "evaluator_infrastructure":
            if task.get("setup_stage") != "audited_exact_config":
                raise ValueError(
                    f"{task['task_id']} has an unknown infrastructure stage"
                )
            if (
                not isinstance(task.get("error_code"), str)
                or not task["error_code"].startswith("exact_config_")
                or not isinstance(task.get("error"), str)
                or not task["error"]
            ):
                raise ValueError(
                    f"{task['task_id']} lacks a safe exact-config diagnostic"
                )
            if (
                task.get("semantic_pass", "missing") is not None
                or task.get("semantic_equivalence_assessed") is not False
                or task.get("directions") != {}
                or task.get("docker_returncode", "missing") is not None
            ):
                raise ValueError(
                    f"{task['task_id']} infrastructure result is not neutral"
                )
            if not alias_retry_enabled:
                raise ValueError(
                    f"{task['task_id']} exact-config diagnostic lacks retry mode"
                )
            continue
        operator_evidence = task.get("init_next_operator_evidence")
        if operator_evidence is not None:
            _validate_init_next_operator_evidence(
                task,
                operator_evidence,
                preflight_enabled=(
                    export_preflight_enabled
                    or report["selection"].get("frozen_input") is not None
                ),
            )
            if operator_evidence.get("mode") == SANY_OPERATOR_EXPORT_MODE:
                init_name = operator_evidence["operators"]["init"]["name"]
                next_name = operator_evidence["operators"]["next"]["name"]
                dynamic_paths = (init_name, next_name) != ("Init", "Next")
                expected_paths = {
                    "oracle_init_operator_path": [init_name],
                    "oracle_next_operator_path": [next_name],
                    "candidate_init_operator_path": [init_name],
                    "candidate_next_operator_path": [next_name],
                }
                for key, value in expected_paths.items():
                    if alias_retry_enabled:
                        # The exact configured SPECIFICATION may deliberately
                        # select a different exported behavior. The configured
                        # alias validator below is authoritative in this mode.
                        continue
                    if (dynamic_paths or exact_config_semantics) and task.get(key) != value:
                        raise ValueError(
                            f"{task['task_id']} configured export path drift: {key}"
                        )
                    if (
                        not dynamic_paths
                        and not exact_config_semantics
                        and task.get(key) is not None
                    ):
                        raise ValueError(
                            f"{task['task_id']} standard export must not set {key}"
                        )
        elif export_preflight_enabled:
            raise ValueError(
                f"{task['task_id']} explicit preflight lacks Init/Next evidence"
            )
        overrides = task.get("nullary_operator_overrides", {})
        evidence = task.get("nullary_operator_override_evidence")
        if evidence is not None and not (
            retry_enabled or model_value_retry_enabled
        ):
            raise ValueError(
                f"{task['task_id']} override evidence requires explicit retry"
            )
        if (retry_enabled or model_value_retry_enabled) and evidence is None:
            raise ValueError(
                f"{task['task_id']} explicit retry lacks audit evidence"
            )
        if retry_enabled:
            expected_overrides, expected_evidence = (
                infer_audited_nullary_self_overrides(task)
            )
            if overrides != expected_overrides or evidence != expected_evidence:
                raise ValueError(
                    f"{task['task_id']} nullary override evidence drift"
                )
        if model_value_retry_enabled:
            expected_overrides, expected_evidence = (
                infer_audited_nullary_model_value_overrides(task)
            )
            if overrides != expected_overrides or evidence != expected_evidence:
                raise ValueError(
                    f"{task['task_id']} nullary model-value override evidence drift"
                )
        binding_evidence = task.get("config_binding_evidence")
        if binding_evidence is not None and not config_retry_enabled:
            raise ValueError(
                f"{task['task_id']} config-binding evidence requires explicit retry"
            )
        if config_retry_enabled and binding_evidence is None:
            raise ValueError(
                f"{task['task_id']} explicit config-binding retry lacks evidence"
            )
        if config_retry_enabled:
            expected_bindings, expected_evidence = infer_audited_config_bindings(
                task,
                include_exported_operator_substitutions=(
                    "exported_operator_substitutions" in task
                ),
                configured_behavior_substitutions=task.get(
                    "configured_behavior_substitutions", {}
                ),
            )
            for key, value in expected_bindings.items():
                if key == "config_scope_extends" and key not in task:
                    # Reports frozen before external standard-module closure
                    # became explicit remain self-validating under their
                    # original wrapper. New reports must carry the field.
                    continue
                empty = [] if isinstance(value, list) else {}
                if task.get(key, empty) != value:
                    raise ValueError(
                        f"{task['task_id']} config-binding mapping drift: {key}"
                    )
            legacy_evidence = (
                isinstance(binding_evidence, dict)
                and binding_evidence.get("mode") == CONFIG_BINDING_RETRY_MODE
                and "reachable_extends_modules" not in binding_evidence
            )
            if legacy_evidence:
                for item in binding_evidence.get("scanned_local_modules", []):
                    path = ROOT / item["source_path"]
                    if (
                        path.is_symlink()
                        or not path.is_file()
                        or sha256(path.read_bytes()) != item["source_sha256"]
                    ):
                            raise ValueError(
                                f"{task['task_id']} legacy config-binding source drift"
                            )
            else:
                expected_for_validation = expected_evidence
                actual_environment = binding_evidence.get(
                    "root_operator_environment", {}
                )
                expected_environment = expected_evidence.get(
                    "root_operator_environment", {}
                )
                if (
                    isinstance(actual_environment, dict)
                    and isinstance(expected_environment, dict)
                    and "external_extends" not in actual_environment
                    and "external_extends" in expected_environment
                ):
                    expected_for_validation = {
                        **expected_evidence,
                        "root_operator_environment": {
                            key: value
                            for key, value in expected_environment.items()
                            if key != "external_extends"
                        },
                    }
                if binding_evidence != expected_for_validation:
                    raise ValueError(
                        f"{task['task_id']} config-binding evidence drift"
                    )
        alias_evidence = task.get("configured_spec_alias_evidence")
        if alias_evidence is not None and not alias_retry_enabled:
            raise ValueError(
                f"{task['task_id']} configured-spec evidence requires explicit retry"
            )
        if alias_retry_enabled and alias_evidence is None:
            raise ValueError(
                f"{task['task_id']} explicit configured-spec retry lacks evidence"
            )
        if alias_retry_enabled:
            expected_aliases, expected_alias_evidence = (
                infer_audited_configured_spec_aliases(
                    task,
                    include_configured_semantics=exact_config_semantics,
                )
            )
            if (
                expected_alias_evidence["specification_definition"].get("mode")
                == EXPORTED_CONFIGURED_SPEC_MODE
            ):
                expected_state = infer_exported_state_variables(task)
                if task.get("variables") != expected_state["names"]:
                    raise ValueError(
                        f"{task['task_id']} exported configured-spec state drift"
                    )
                expected_alias_evidence = {
                    **expected_alias_evidence,
                    "state_variables": expected_state,
                }
            for key, value in expected_aliases.items():
                if task.get(key) != value:
                    raise ValueError(
                        f"{task['task_id']} configured-spec mapping drift: {key}"
                    )
            if task.get("candidate_init_operator_path") != expected_aliases[
                "oracle_init_operator_path"
            ] or task.get("candidate_next_operator_path") != expected_aliases[
                "oracle_next_operator_path"
            ]:
                raise ValueError(
                    f"{task['task_id']} configured-spec diagnostic candidate drift"
                )
            if task.get("candidate_state_constraints", []) != expected_aliases.get(
                "oracle_state_constraints", []
            ) or task.get("candidate_action_constraints", []) != expected_aliases.get(
                "oracle_action_constraints", []
            ):
                raise ValueError(
                    f"{task['task_id']} configured-spec diagnostic constraint drift"
                )
            if alias_evidence != expected_alias_evidence:
                raise ValueError(
                    f"{task['task_id']} configured-spec alias evidence drift"
                )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--image", default="tla-agent-bench:semantic-current")
    parser.add_argument("--timeout-seconds", type=int, default=TIMEOUT_SECONDS)
    parser.add_argument(
        "--audited-timeout-retry",
        action="store_true",
        help=(
            "explicitly allow 61-120 seconds only for tasks selected from a "
            "frozen report that records SANY-clean bidirectional timeouts"
        ),
    )
    parser.add_argument(
        "--probe-count",
        type=int,
        default=PROBE_COUNT,
        help=(
            "number of tasks in this batch (1-10); use a smaller explicit "
            "count for the final eligible batch"
        ),
    )
    parser.add_argument(
        "--task-id",
        action="append",
        help=(
            "select an exact currently eligible audited task; repeat for a batch "
            "and set --probe-count to the same count"
        ),
    )
    parser.add_argument("--exclude-report", type=Path, action="append")
    parser.add_argument("--frozen-input", type=Path)
    parser.add_argument(
        "--frozen-task-id",
        action="append",
        help="select a task from --frozen-input; repeat for an audited retry subset",
    )
    parser.add_argument(
        "--probe-version", default="declared-surface-smallest10-v1"
    )
    parser.add_argument(
        "--audited-nullary-self-override-retry",
        action="store_true",
        help=(
            "explicitly infer only source-verified root nullary `Op = Op` "
            "bindings; default probing remains fail-closed"
        ),
    )
    parser.add_argument(
        "--audited-nullary-model-value-override-retry",
        action="store_true",
        help=(
            "explicitly infer only source-verified root nullary "
            "`Op = modelValue` bindings with source-absent identifier RHSs"
        ),
    )
    parser.add_argument(
        "--audited-config-binding-retry",
        action="store_true",
        help=(
            "explicitly infer source-verified directly inherited constants "
            "and source-absent config-only model values"
        ),
    )
    parser.add_argument(
        "--audited-configured-spec-alias-retry",
        action="store_true",
        help=(
            "recover source-audited Init/Next paths from the exact configured "
            "SPECIFICATION operator; may compose with config-binding retry"
        ),
    )
    parser.add_argument(
        "--audited-exact-config-semantics",
        action="store_true",
        help=(
            "preserve source-audited Init/Next substitutions plus state and "
            "action constraints from the exact configured SPECIFICATION"
        ),
    )
    parser.add_argument(
        "--sany-operator-export-preflight",
        action="store_true",
        help=(
            "explicitly let pinned SANY verify inherited exported Init/Next "
            "for the smallest candidates; default selection remains textual"
        ),
    )
    parser.add_argument(
        "--all-parser-supported-surfaces",
        action="store_true",
        help=(
            "with explicit SANY export preflight, include every parser-supported "
            "no-contract audit surface instead of high-confidence surfaces only"
        ),
    )
    parser.add_argument(
        "--operator-export-rank-limit",
        type=int,
        default=SANY_OPERATOR_EXPORT_RANK_LIMIT,
        help=(
            "maximum raw source-size rank eligible for the explicit SANY "
            "operator-export preflight (default: 18)"
        ),
    )
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if (
        args.timeout_seconds < 1
        or args.timeout_seconds > MAX_AUDITED_TIMEOUT_RETRY_SECONDS
    ):
        parser.error("--timeout-seconds must be between 1 and 120")
    if args.audited_timeout_retry:
        if args.timeout_seconds <= TIMEOUT_SECONDS:
            parser.error(
                "--audited-timeout-retry requires --timeout-seconds above 60"
            )
        if args.frozen_input is None:
            parser.error("--audited-timeout-retry requires --frozen-input")
    elif args.timeout_seconds > TIMEOUT_SECONDS:
        parser.error(
            "--timeout-seconds above 60 requires --audited-timeout-retry"
        )
    if args.probe_count < 1 or args.probe_count > PROBE_COUNT:
        parser.error(f"--probe-count must be between 1 and {PROBE_COUNT}")
    if args.operator_export_rank_limit < 1:
        parser.error("--operator-export-rank-limit must be positive")
    for attribute in ("output", "frozen_input"):
        value = getattr(args, attribute)
        if value is not None and not value.is_absolute():
            setattr(args, attribute, (ROOT / value).resolve())
    if args.exclude_report is not None:
        args.exclude_report = [
            value.resolve() if value.is_absolute() else (ROOT / value).resolve()
            for value in args.exclude_report
        ]
    if args.exclude_report and args.frozen_input is not None:
        parser.error("--exclude-report and --frozen-input are mutually exclusive")
    if args.task_id and (args.exclude_report or args.frozen_input is not None):
        parser.error("--task-id cannot be used with excluded or frozen reports")
    if args.frozen_task_id and args.frozen_input is None:
        parser.error("--frozen-task-id requires --frozen-input")
    if args.sany_operator_export_preflight and args.frozen_input is not None:
        parser.error(
            "--sany-operator-export-preflight cannot be used with --frozen-input"
        )
    if (
        args.all_parser_supported_surfaces
        and not args.sany_operator_export_preflight
    ):
        parser.error(
            "--all-parser-supported-surfaces requires "
            "--sany-operator-export-preflight"
        )
    if sum(
        (
            args.audited_nullary_self_override_retry,
            args.audited_nullary_model_value_override_retry,
            args.audited_config_binding_retry,
        )
    ) > 1:
        parser.error("audited retry modes are mutually exclusive")
    if (
        args.sany_operator_export_preflight
        and args.audited_configured_spec_alias_retry
    ):
        parser.error(
            "SANY operator-export and configured-spec alias preflights are "
            "mutually exclusive"
        )
    if (
        args.audited_exact_config_semantics
        and not args.audited_configured_spec_alias_retry
    ):
        parser.error(
            "--audited-exact-config-semantics requires "
            "--audited-configured-spec-alias-retry"
        )
    if args.check:
        validate_report(json.loads(args.output.read_text(encoding="utf-8")))
        return 0
    legacy_exclude = (
        args.exclude_report[0]
        if args.exclude_report is not None and len(args.exclude_report) == 1
        else None
    )
    multi_excludes = (
        args.exclude_report
        if args.exclude_report is not None and len(args.exclude_report) > 1
        else None
    )
    with exclusive_host_probe_lock():
        report = build_report(
            image=args.image,
            timeout_seconds=args.timeout_seconds,
            exclude_report=legacy_exclude,
            exclude_reports=multi_excludes,
            frozen_input=args.frozen_input,
            frozen_task_ids=args.frozen_task_id,
            probe_version=args.probe_version,
            audited_nullary_self_override_retry=(
                args.audited_nullary_self_override_retry
            ),
            audited_nullary_model_value_override_retry=(
                args.audited_nullary_model_value_override_retry
            ),
            audited_config_binding_retry=args.audited_config_binding_retry,
            audited_configured_spec_alias_retry=(
                args.audited_configured_spec_alias_retry
            ),
            audited_exact_config_semantics=(
                args.audited_exact_config_semantics
            ),
            sany_operator_export_preflight=args.sany_operator_export_preflight,
            all_parser_supported_surfaces=args.all_parser_supported_surfaces,
            operator_export_rank_limit=args.operator_export_rank_limit,
            probe_count=args.probe_count,
            audited_timeout_retry=args.audited_timeout_retry,
            explicit_task_ids=args.task_id,
        )
    validate_report(report)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
