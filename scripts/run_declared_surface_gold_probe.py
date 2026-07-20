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
from typing import Any, Sequence

import yaml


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
MODULE_HEADER = re.compile(
    rb"(?m)^(\s*-{4,}\s*MODULE\s+)([A-Za-z][A-Za-z0-9_]*)(\s*-{4,}\s*)$"
)
OPERATOR = re.compile(
    rb"(?m)^[ \t]*(Init|Next)[ \t]*(?:\\([^\\r\\n]*\\))?[ \t]*=="
)
CONFIG_DIRECTIVE = re.compile(
    r"^(CONSTANTS?|SPECIFICATION|INIT|NEXT|INVARIANTS?|PROPERTIES?|"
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
    r"^([A-Za-z][A-Za-z0-9_]*)[ \t]*\("
)
MODULE_HEADER_TEXT = re.compile(
    r"^[ \t]*-{4,}[ \t]+MODULE[ \t]+"
    r"([A-Za-z][A-Za-z0-9_]*)[ \t]+-{4,}[ \t]*$"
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
NULLARY_OVERRIDE_RETRY_MODE = "audited_root_nullary_self_assignment_v1"
CONFIG_BINDING_RETRY_MODE = "audited_source_grounded_config_bindings_v1"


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


def select_probes(
    *,
    root: Path = ROOT,
    audit_path: Path = AUDIT,
    count: int = PROBE_COUNT,
    exclude_task_ids: set[str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return the smallest eligible roots and explicit excluded records."""

    audit = load_yaml(audit_path)
    excluded_ids = exclude_task_ids or set()
    eligible: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    for record in audit["tasks"]:
        if record["classification"] != CLASSIFICATION:
            continue
        if record["semantic_contract_evidence"]["present"]:
            continue
        task_id = record["task_id"]
        source_path = root / record["root"]["local_path"]
        manifest_path = root / record["manifest_path"]
        package_path = manifest_path.parent
        source = source_path.read_bytes()
        reason: str | None = None
        if task_id in excluded_ids:
            reason = "excluded_by_report"
        elif (package_path / "semantic-contract.yaml").exists():
            reason = "working_tree_semantic_contract_present"
        elif sha256(source) != record["root"]["sha256"]:
            reason = "source_hash_mismatch"
        elif not has_init_next(source):
            reason = "init_next_not_verified"
        else:
            try:
                verified_header_rename(source, record["root"]["module_name"])
            except ValueError:
                reason = "header_rename_not_verified"
        manifest = load_yaml(manifest_path)
        configs = imported_configs(manifest)
        if reason is None and not configs:
            reason = "no_imported_config"
        if reason is not None:
            excluded.append(
                {
                    "task_id": task_id,
                    "source_bytes": len(source),
                    "reason": reason,
                }
            )
            continue
        config = configs[0]
        eligible.append(
            {
                "task_id": task_id,
                "domain": record["domain"],
                "manifest_path": record["manifest_path"],
                "package_path": str(Path(record["manifest_path"]).parent),
                "source_path": record["root"]["local_path"],
                "source_bytes": len(source),
                "source_sha256": record["root"]["sha256"],
                "module_name": record["root"]["module_name"],
                "constants": record["declared_surface"]["constants"],
                "variables": record["declared_surface"]["variables"],
                "config_local_path": config["local_path"],
                "config_upstream_path": config["upstream_path"],
                "config_sha256": config["sha256"],
            }
        )
    eligible.sort(key=lambda item: (item["source_bytes"], item["task_id"]))
    excluded.sort(key=lambda item: (item["source_bytes"], item["task_id"]))
    return eligible[:count], excluded


def constants_only(config_text: str) -> str:
    # Keep this import local so selection and report checks do not depend on
    # evaluator dependencies beyond the repository's normal environment.
    import sys

    sys.path.insert(0, str(ROOT / "src"))
    from tla_agent_bench.breadth_semantic import extract_constant_config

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
            definitions.setdefault(parameterized.group(1), []).append(
                {
                    "line": line_number,
                    "text": original_lines[line_number - 1].strip(),
                    "arity": "parameterized",
                }
            )
    if depth != 0:
        raise ValueError("source module nesting is unbalanced")
    return definitions


def _root_constant_declarations(source_text: str) -> dict[str, dict[str, Any]]:
    """Return conservative outer-module constant declaration evidence."""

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
        while index < len(lines) and (
            not lines[index].strip() or lines[index][:1].isspace()
        ):
            pieces.append(lines[index])
            index += 1
        declaration_text = "\n".join(pieces)
        names = re.findall(r"\b([A-Za-z][A-Za-z0-9_]*)\b", declaration_text)
        for name in names:
            if name in declarations:
                raise ValueError(f"duplicate root constant declaration: {name}")
            declarations[name] = {
                "line": start,
                "text": original[start - 1].strip(),
            }
    if depth != 0:
        raise ValueError("source module nesting is unbalanced")
    return declarations


def _direct_extended_modules(source_text: str) -> list[str]:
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


def infer_audited_config_bindings(
    probe: dict[str, Any],
    *,
    root: Path = ROOT,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Classify non-root config bindings from exact local source evidence.

    Eligible bindings are either constants declared by a directly extended
    local module or config-only model-value declarations whose left-hand name
    occurs in no local source declaration or definition. Everything else is
    rejected rather than guessed.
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
    root_constants = _root_constant_declarations(source_text)
    definitions = _root_operator_definitions(source_text)

    scanned_local_modules: list[dict[str, Any]] = []
    all_local_constant_declarations: dict[str, list[dict[str, Any]]] = {}
    all_local_operator_definitions: dict[str, list[dict[str, Any]]] = {}
    local_tla_paths = sorted(
        package.rglob("*.tla"),
        key=lambda path: path.relative_to(package).as_posix(),
    )
    if not local_tla_paths:
        raise ValueError(f"{probe['task_id']}: package has no local TLA modules")
    for module_path in local_tla_paths:
        if module_path.is_symlink() or not module_path.is_file():
            raise ValueError(
                f"{probe['task_id']}: local TLA module must be a regular file: "
                f"{module_path.relative_to(package).as_posix()}"
            )
        module_bytes = module_path.read_bytes()
        module_text = module_bytes.decode("utf-8")
        headers = [
            match
            for line in module_text.splitlines()
            if (match := MODULE_HEADER_TEXT.fullmatch(line)) is not None
        ]
        if len(headers) != 1:
            raise ValueError(
                f"{probe['task_id']}: local TLA module must have exactly one "
                f"outer header: {module_path.relative_to(package).as_posix()}"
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

    local_module_constants: dict[str, list[dict[str, Any]]] = {}
    module_evidence: list[dict[str, Any]] = []
    for module in _direct_extended_modules(source_text):
        matches = sorted(package.rglob(f"{module}.tla"))
        if not matches:
            continue  # standard-library module, unavailable in the package
        if len(matches) != 1:
            raise ValueError(
                f"{probe['task_id']}: ambiguous directly extended module {module}"
            )
        module_path = matches[0]
        module_bytes = module_path.read_bytes()
        module_text = module_bytes.decode("utf-8")
        headers = [
            match
            for line in module_text.splitlines()
            if (match := MODULE_HEADER_TEXT.fullmatch(line)) is not None
        ]
        if len(headers) != 1 or headers[0].group(1) != module:
            raise ValueError(
                f"{probe['task_id']}: local EXTENDS module header mismatch: {module}"
            )
        declarations = _root_constant_declarations(module_text)
        relative = module_path.relative_to(root).as_posix()
        module_evidence.append(
            {
                "module": module,
                "source_path": relative,
                "source_sha256": sha256(module_bytes),
            }
        )
        for name, declaration in declarations.items():
            local_module_constants.setdefault(name, []).append(
                {**declaration, "module": module, "source_path": relative}
            )

    all_local_names = set(all_local_constant_declarations).union(
        all_local_operator_definitions
    )
    assignments = _constant_assignment_evidence(config_bytes.decode("utf-8"))
    by_name: dict[str, list[dict[str, Any]]] = {}
    for assignment in assignments:
        by_name.setdefault(assignment["name"], []).append(assignment)

    inherited: dict[str, str] = {}
    model_values: dict[str, str] = {}
    entries: list[dict[str, Any]] = []
    for name in sorted(by_name):
        if name in root_constants:
            continue
        occurrences = by_name[name]
        if len(occurrences) != 1:
            raise ValueError(
                f"{probe['task_id']}: ambiguous config assignment for {name}"
            )
        assignment = occurrences[0]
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
                    ]
                }
            )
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
        entries.append(
            {
                "kind": "config_only_model_value",
                "name": name,
                "assigned_value": value,
                "config_line": assignment["line"],
                "config_text": assignment["text"],
                "absent_from_local_source_names": True,
            }
        )

    original_constants = list(probe["constants"])
    original_set = set(original_constants)
    if original_set != set(root_constants) and original_set != set(
        root_constants
    ).union(inherited):
        raise ValueError(f"{probe['task_id']}: declared constant evidence drift")
    enriched = {
        "constants": [
            *original_constants,
            *sorted(set(inherited) - set(original_constants)),
        ],
        "config_model_values": model_values,
        "inherited_constant_bindings": inherited,
    }
    evidence = {
        "mode": CONFIG_BINDING_RETRY_MODE,
        "source_path": probe["source_path"],
        "source_sha256": probe["source_sha256"],
        "config_local_path": probe["config_local_path"],
        "config_sha256": probe["config_sha256"],
        "direct_local_modules": module_evidence,
        "scanned_local_modules": scanned_local_modules,
        "assignments": entries,
    }
    return enriched, evidence


def _constant_assignment_evidence(config_text: str) -> list[dict[str, Any]]:
    """Parse simple identifier assignments in TLC CONSTANT(S) blocks."""

    assignments: list[dict[str, Any]] = []
    collecting = False
    for line_number, raw_line in enumerate(config_text.splitlines(), start=1):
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
            continue
        constant_prefix = re.match(r"^CONSTANTS?\b(.*)$", line, re.IGNORECASE)
        if constant_prefix is not None:
            line = constant_prefix.group(1).strip()
            if not line:
                continue
        match = SIMPLE_CONFIG_ASSIGNMENT.fullmatch(line)
        if match is None:
            continue
        assignments.append(
            {
                "name": match.group(1),
                "operator": match.group(2),
                "value": match.group(3),
                "line": line_number,
                "text": raw_line.strip(),
            }
        )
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
    overrides = probe.get("nullary_operator_overrides", {})
    if overrides:
        contract["nullary_operator_overrides"] = overrides
    model_values = probe.get("config_model_values", {})
    if model_values:
        contract["config_model_values"] = model_values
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
                "evaluate-breadth-semantics",
                "/task/breadth-task.yaml",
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
    return [{key: task[key] for key in keys} for task in tasks]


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
    audited_config_binding_retry: bool = False,
    probe_count: int = PROBE_COUNT,
) -> dict[str, Any]:
    if probe_count < 1 or probe_count > PROBE_COUNT:
        raise ValueError(f"probe_count must be between 1 and {PROBE_COUNT}")
    if audited_nullary_self_override_retry and audited_config_binding_retry:
        raise ValueError("audited retry modes are mutually exclusive")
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
    if requested_exclusions and frozen_input is not None:
        raise ValueError("--exclude-report and --frozen-input are mutually exclusive")
    if frozen_task_ids is not None and frozen_input is None:
        raise ValueError("frozen task IDs require --frozen-input")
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
        )
        if len(probes) != probe_count:
            raise ValueError(
                f"only {len(probes)} eligible probes remain; request that "
                "count explicitly with --probe-count"
            )
    results = []
    for rank, probe in enumerate(probes, start=1):
        if audited_nullary_self_override_retry:
            overrides, evidence = infer_audited_nullary_self_overrides(probe)
            probe = {
                **probe,
                "nullary_operator_overrides": overrides,
                "nullary_operator_override_evidence": evidence,
            }
        elif audited_config_binding_retry:
            bindings, evidence = infer_audited_config_bindings(probe)
            probe = {
                **probe,
                **bindings,
                "config_binding_evidence": evidence,
            }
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
        "classification": CLASSIFICATION,
        "requires_semantic_contract_absent": True,
        "order": ["source_bytes", "task_id"],
        "count": probe_count,
        "requires_verified_init_next": True,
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
            "audited_nullary_self_override_retry": (
                audited_nullary_self_override_retry
            ),
            "nullary_operator_override_policy": (
                NULLARY_OVERRIDE_RETRY_MODE
                if audited_nullary_self_override_retry
                else "disabled"
            ),
            "audited_config_binding_retry": audited_config_binding_retry,
            "config_binding_policy": (
                CONFIG_BINDING_RETRY_MODE
                if audited_config_binding_retry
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
    if report["execution"]["timeout_seconds_per_direction"] > TIMEOUT_SECONDS:
        raise ValueError("probe timeout exceeds 60 seconds per direction")
    retry_enabled = report["execution"].get(
        "audited_nullary_self_override_retry", False
    )
    if retry_enabled not in {True, False}:
        raise ValueError("audited nullary retry flag must be boolean")
    retry_policy = report["execution"].get(
        "nullary_operator_override_policy",
        "disabled",
    )
    expected_policy = (
        NULLARY_OVERRIDE_RETRY_MODE if retry_enabled else "disabled"
    )
    if retry_policy != expected_policy:
        raise ValueError("audited nullary retry policy differs")
    config_retry_enabled = report["execution"].get(
        "audited_config_binding_retry", False
    )
    if config_retry_enabled not in {True, False}:
        raise ValueError("audited config-binding retry flag must be boolean")
    if retry_enabled and config_retry_enabled:
        raise ValueError("audited retry modes must be mutually exclusive")
    config_retry_policy = report["execution"].get(
        "config_binding_policy", "disabled"
    )
    expected_config_policy = (
        CONFIG_BINDING_RETRY_MODE if config_retry_enabled else "disabled"
    )
    if config_retry_policy != expected_config_policy:
        raise ValueError("audited config-binding retry policy differs")
    _validate_selection_exclusions(report["selection"], root=ROOT)
    frozen_task_ids = report["selection"].get("frozen_task_ids")
    if frozen_task_ids is not None and actual_ids != frozen_task_ids:
        raise ValueError("frozen task subset differs from report task order")
    for task in report["tasks"]:
        if task.get("official_pass", "missing") is not None:
            raise ValueError(f"{task['task_id']} official_pass must be null")
        if task["source_sha256"] != sha256(
            (ROOT / task["source_path"]).read_bytes()
        ):
            raise ValueError(f"{task['task_id']} source drift")
        if not task["header_rename"]["reversible_header_only"]:
            raise ValueError(f"{task['task_id']} rename was not verified")
        overrides = task.get("nullary_operator_overrides", {})
        evidence = task.get("nullary_operator_override_evidence")
        if evidence is not None and not retry_enabled:
            raise ValueError(
                f"{task['task_id']} override evidence requires explicit retry"
            )
        if retry_enabled and evidence is None:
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
                task
            )
            for key, value in expected_bindings.items():
                if task.get(key, {}) != value:
                    raise ValueError(
                        f"{task['task_id']} config-binding mapping drift: {key}"
                    )
            if binding_evidence != expected_evidence:
                raise ValueError(
                    f"{task['task_id']} config-binding evidence drift"
                )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--image", default="tla-agent-bench:semantic-current")
    parser.add_argument("--timeout-seconds", type=int, default=TIMEOUT_SECONDS)
    parser.add_argument(
        "--probe-count",
        type=int,
        default=PROBE_COUNT,
        help=(
            "number of tasks in this batch (1-10); use a smaller explicit "
            "count for the final eligible batch"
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
        "--audited-config-binding-retry",
        action="store_true",
        help=(
            "explicitly infer source-verified directly inherited constants "
            "and source-absent config-only model values"
        ),
    )
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.timeout_seconds < 1 or args.timeout_seconds > TIMEOUT_SECONDS:
        parser.error("--timeout-seconds must be between 1 and 60")
    if args.probe_count < 1 or args.probe_count > PROBE_COUNT:
        parser.error(f"--probe-count must be between 1 and {PROBE_COUNT}")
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
    if args.frozen_task_id and args.frozen_input is None:
        parser.error("--frozen-task-id requires --frozen-input")
    if (
        args.audited_nullary_self_override_retry
        and args.audited_config_binding_retry
    ):
        parser.error("audited retry modes are mutually exclusive")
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
        audited_config_binding_retry=args.audited_config_binding_retry,
        probe_count=args.probe_count,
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
