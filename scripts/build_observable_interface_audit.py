#!/usr/bin/env python3
"""Fail-closed observable-interface generation from committed exact evidence."""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_contract_scaffolding_audit import (  # noqa: E402
    _split_declaration_items,
    _strip_comments_and_strings,
    parse_top_level_surface,
)


OUTPUT = ROOT / "registry/observable-interface-generation-audit-v1.yaml"
GENERATED_AT = "2026-07-21"
SIGNATURE = re.compile(r"^([A-Za-z][A-Za-z0-9_]*)(?:\((.*)\))?$")
DEFINITION = re.compile(
    r"(?ms)^(?:ASSUMPTION[ \t]+)?([A-Za-z][A-Za-z0-9_]*)"
    r"[ \t]*(?:\((.*?)\))?[ \t]*=="
)
HEADING = re.compile(r"(?m)^##[ \t]+(.+?)[ \t]*$")
BULLET = re.compile(
    r"(?ms)^-[ \t]+([^:\n]+):[ \t]*(.*?)(?=^-[ \t]+[^:\n]+:|\Z)"
)
CODE = re.compile(r"`([^`]+)`", re.DOTALL)
EXPLICIT_OPERATOR_SENTENCE = re.compile(
    r"(?ms)^Expose (?:nullary|unary|binary) operators "
    r"(.*?)(?=^Expose (?:nullary|unary|binary) operators |^Auxiliary state|\Z)"
)
COMBINED_EXPOSE_SENTENCE = re.compile(
    r"(?ms)^Expose constant `[^`]+`; variable `[^`]+`; operators "
    r"(.*?); and[ \t\r\n]+the lifecycle-state[ \t\r\n]+and[ \t\r\n]+"
    r"state-set names described above\."
)
LIFECYCLE_STATE_SENTENCE = re.compile(
    r"(?ms)^The lifecycle states used at this refinement level are (.*?)\."
)
STATE_SET_SENTENCE = re.compile(
    r"(?ms)^Use the exact variable `[^`]+`\..*?Expose the tuple "
    r"(.*?)[ \t\r\n]+and[ \t\r\n]+the state sets (.*?)\."
)

ACTION_LABELS = {
    "action",
    "actions",
    "required actions",
    "required actions and signatures",
}
OPERATOR_LABELS = {
    "operators",
    "required operators",
    "candidate semantic entry points",
    "other initialization/specification operators",
    "required source-compatible operators",
    "required specification operator",
    "initialization/transition/specification operators present upstream",
    "property operators present upstream",
    "initialization/transition/specification operators",
    "state and behavior operators",
    "derived refinement operators",
    "message and classification helpers",
    "other operators",
}
AMBIGUOUS_LABEL_TERMS = ("action", "operator", "helper", "combinator")


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def head_paths() -> set[str]:
    result = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return set(result.stdout.splitlines())


def head_blob(path: str) -> bytes:
    return subprocess.run(
        ["git", "show", f"HEAD:{path}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout


def yaml_blob(path: str) -> dict[str, Any]:
    value = yaml.safe_load(head_blob(path).decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected mapping at HEAD:{path}")
    return value


def resolve_head_path(path: str, paths: set[str]) -> str:
    if path in paths:
        return path
    matches = sorted(item for item in paths if item.casefold() == path.casefold())
    if len(matches) != 1:
        raise ValueError(f"committed_path_not_unique:{path}")
    return matches[0]


def observable_section(prompt: str) -> tuple[str, str]:
    headings = list(HEADING.finditer(prompt))
    matches = [item for item in headings if item.group(1) == "Observable Interface"]
    if len(matches) != 1:
        raise ValueError("observable_interface_heading_not_unique")
    match = matches[0]
    later = [item for item in headings if item.start() > match.end()]
    end = later[0].start() if later else len(prompt)
    section = prompt[match.end() : end]
    if not section.strip():
        raise ValueError("observable_interface_section_empty")
    return section, sha256(section.encode("utf-8"))


def split_signatures(content: str) -> list[str]:
    values: list[str] = []
    for code in CODE.findall(content):
        normalized = " ".join(code.split())
        try:
            chunks = _split_declaration_items(normalized)
        except ValueError as error:
            raise ValueError("unbalanced_prompt_signature") from error
        values.extend(chunks)
    return values


def signature_record(value: str) -> dict[str, Any]:
    match = SIGNATURE.fullmatch(value.strip())
    if match is None:
        raise ValueError(f"non_signature_code_span:{value.strip()}")
    name = match.group(1)
    raw_parameters = match.group(2)
    if raw_parameters is None:
        parameters: list[str] = []
    else:
        try:
            parameters = _split_declaration_items(raw_parameters)
        except ValueError as error:
            raise ValueError(f"unbalanced_signature:{name}") from error
        if any(not parameter for parameter in parameters):
            raise ValueError(f"empty_signature_parameter:{name}")
    canonical = name + (f"({', '.join(parameters)})" if parameters else "")
    return {
        "name": name,
        "arity": len(parameters),
        "parameters": parameters,
        "signature": canonical,
    }


def prompt_symbols(section: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    actions: list[dict[str, Any]] = []
    operators: list[dict[str, Any]] = []
    saw_recognized = False
    for match in BULLET.finditer(section):
        label = " ".join(match.group(1).split()).casefold()
        body = match.group(2)
        if label in ACTION_LABELS:
            destination = actions
            saw_recognized = True
        elif label in OPERATOR_LABELS:
            destination = operators
            saw_recognized = True
        elif any(term in label for term in AMBIGUOUS_LABEL_TERMS) and label not in {
            "upstream checker entry points"
        }:
            raise ValueError(f"ambiguous_interface_label:{label}")
        else:
            continue
        values = split_signatures(body)
        if not values:
            raise ValueError(f"recognized_label_without_signatures:{label}")
        destination.extend(signature_record(value) for value in values)
    if not saw_recognized:
        matches = list(COMBINED_EXPOSE_SENTENCE.finditer(section))
        if len(matches) > 1:
            raise ValueError("combined_expose_sentence_not_unique")
        values = split_signatures(matches[0].group(1)) if matches else []
        if values:
            saw_recognized = True
            operators.extend(signature_record(value) for value in values)
    if not saw_recognized:
        matches = list(EXPLICIT_OPERATOR_SENTENCE.finditer(section))
        values = [
            value
            for match in matches
            for value in split_signatures(match.group(1))
        ]
        if values:
            saw_recognized = True
            operators.extend(signature_record(value) for value in values)
    if not saw_recognized:
        raise ValueError("no_explicit_action_or_operator_labels")
    for kind, records in (("action", actions), ("operator", operators)):
        by_name: dict[str, set[tuple[int, str]]] = {}
        for record in records:
            by_name.setdefault(record["name"], set()).add(
                (record["arity"], record["signature"])
            )
        conflicts = sorted(name for name, values in by_name.items() if len(values) > 1)
        if conflicts:
            raise ValueError(f"conflicting_{kind}_signatures:" + ",".join(conflicts))
    overlap = sorted({item["name"] for item in actions} & {item["name"] for item in operators})
    if overlap:
        raise ValueError("action_operator_overlap:" + ",".join(overlap))
    unique_actions = {item["signature"]: item for item in actions}
    unique_operators = {item["signature"]: item for item in operators}
    return (
        [unique_actions[key] for key in sorted(unique_actions)],
        [unique_operators[key] for key in sorted(unique_operators)],
    )


def cross_referenced_prompt_operators(
    prompt: str, section: str
) -> list[dict[str, Any]]:
    """Resolve one exact prompt-local cross-reference without semantic inference."""
    if not COMBINED_EXPOSE_SENTENCE.search(section):
        return []
    state_matches = list(LIFECYCLE_STATE_SENTENCE.finditer(prompt))
    set_matches = list(STATE_SET_SENTENCE.finditer(prompt))
    if len(state_matches) != 1 or len(set_matches) != 1:
        raise ValueError("described_lifecycle_names_not_unique")
    values = [
        *split_signatures(state_matches[0].group(1)),
        *split_signatures(set_matches[0].group(1)),
        *split_signatures(set_matches[0].group(2)),
    ]
    records = {item["signature"]: item for item in map(signature_record, values)}
    return [records[key] for key in sorted(records)]


def operator_definitions(blob: bytes, module: dict[str, str]) -> list[dict[str, Any]]:
    text = _strip_comments_and_strings(blob.decode("utf-8"))
    records = []
    for match in DEFINITION.finditer(text):
        raw_parameters = match.group(2)
        parameters = (
            [] if raw_parameters is None else _split_declaration_items(raw_parameters)
        )
        records.append(
            {
                "name": match.group(1),
                "arity": len(parameters),
                "module": module["module"],
                "path": module["path"],
                "upstream_path": module["upstream_path"],
                "sha256": module["sha256"],
                "line": text.count("\n", 0, match.start()) + 1,
                "immutable_url": module["immutable_url"],
            }
        )
    return records


def interface_supported_surface(surface: dict[str, Any]) -> bool:
    """Accept SANY-valid same-module PlusCal state redeclarations only.

    PlusCal source can declare algorithm-visible variables before the algorithm
    and repeat them in its generated TLA+ translation.  The declaration parser
    deliberately reports that fact, but it does not make source-symbol evidence
    ambiguous: both declarations belong to the same immutable module and
    collapse to the same state name.  Every other parser issue remains
    fail-closed here.
    """

    return surface["supported"] or surface.get("issues") == [
        "duplicate_declaration"
    ]


def module_inventory(manifest: dict[str, Any], manifest_path: str) -> list[dict[str, str]]:
    package = str(Path(manifest_path).parent)
    source = manifest["source"]
    records = []
    for item in manifest["local_files"]:
        if item.get("role") not in {"root", "dependency"} or not item["local_path"].endswith(".tla"):
            continue
        path = f"{package}/{item['local_path']}"
        blob = head_blob(path)
        if sha256(blob) != item["sha256"]:
            raise ValueError(f"manifest_module_hash_drift:{path}")
        surface = parse_top_level_surface(blob)
        if not interface_supported_surface(surface):
            raise ValueError(f"unsupported_module_surface:{path}")
        records.append(
            {
                "module": surface["module_name"],
                "path": path,
                "upstream_path": item["upstream_path"],
                "sha256": item["sha256"],
                "immutable_url": (
                    f"{source['repository']}/blob/{source['commit']}/{item['upstream_path']}"
                ),
            }
        )
    if not records:
        raise ValueError("empty_pinned_module_closure")
    return sorted(records, key=lambda item: item["path"])


def render_interface(
    *,
    task_id: str,
    manifest_path: str,
    manifest_blob: bytes,
    prompt_path: str,
    prompt_blob: bytes,
    section_sha: str,
    contract_path: str,
    contract_blob: bytes,
    contract: dict[str, Any],
    modules: list[dict[str, str]],
    actions: list[dict[str, Any]],
    operators: list[dict[str, Any]],
    symbol_evidence: list[dict[str, Any]],
) -> bytes:
    required_constants = list(
        dict.fromkeys(
            [
                *contract["constants"],
                *contract.get("exported_constant_substitutions", {}),
            ]
        )
    )
    root = next(
        item
        for item in modules
        if item["upstream_path"]
        == yaml.safe_load(manifest_blob.decode("utf-8"))["source"]["root"]
    )
    payload = {
        "schema_version": "0.2",
        "artifact_kind": "observable_interface",
        "generation": "fail_closed_prompt_surface_v1",
        "task_id": task_id,
        "evidence_files": [
            {"role": "manifest", "path": manifest_path, "sha256": sha256(manifest_blob)},
            {"role": "prompt", "path": prompt_path, "sha256": sha256(prompt_blob)},
            {"role": "observable_interface_section", "path": prompt_path, "sha256": section_sha},
            {"role": "semantic_contract", "path": contract_path, "sha256": sha256(contract_blob)},
            *[
                {"role": "module", "path": item["path"], "sha256": item["sha256"]}
                for item in modules
            ],
        ],
        "interface": {
            "constants": required_constants,
            "variables": contract["variables"],
            "actions": [item["signature"] for item in actions],
            "operators": [item["signature"] for item in operators],
        },
        "symbol_evidence": symbol_evidence,
        "provenance": [
            {
                "label": "Pinned upstream transition root",
                "url": root["immutable_url"],
                "commit": yaml.safe_load(manifest_blob.decode("utf-8"))["source"]["commit"],
            }
        ],
        "limitations": [
            "Constants and variables are copied from the committed semantic contract; this generator does not infer state semantics.",
            "Actions and operators are included only when explicitly classified in the prompt Observable Interface section and uniquely matched by name and arity in the pinned module closure.",
            "Helper operators not explicitly required by the prompt are intentionally omitted.",
        ],
    }
    return yaml.safe_dump(payload, sort_keys=False, allow_unicode=True).encode("utf-8")


def generator_owned_interface(blob: bytes) -> bool:
    existing = yaml.safe_load(blob.decode("utf-8"))
    return (
        isinstance(existing, dict)
        and existing.get("schema_version") == "0.2"
        and existing.get("generation") == "fail_closed_prompt_surface_v1"
    )


def task_record(
    task_id: str,
    paths: set[str],
    *,
    prompt_blob_override: bytes | None = None,
) -> tuple[dict[str, Any], bytes | None]:
    package = f"breadth-tasks/{task_id}"
    contract_path = f"{package}/semantic-contract.yaml"
    manifest_path = f"{package}/breadth-task.yaml"
    existing_path = f"{package}/observable-interface.yaml"
    record: dict[str, Any] = {
        "task_id": task_id,
        "contract_path": contract_path,
        "output_path": existing_path,
    }
    try:
        contract_blob = head_blob(contract_path)
        contract = yaml.safe_load(contract_blob.decode("utf-8"))
        manifest_blob = head_blob(manifest_path)
        manifest = yaml.safe_load(manifest_blob.decode("utf-8"))
        prompt_path = resolve_head_path(
            f"{package}/{manifest['prompt_path']}", paths
        )
        prompt_blob = (
            prompt_blob_override
            if prompt_blob_override is not None
            else head_blob(prompt_path)
        )
        if existing_path in paths:
            existing_blob = head_blob(existing_path)
            if not generator_owned_interface(existing_blob):
                record.update(
                    {
                        "classification": "preexisting_interface_preserved",
                        "reason": "preexisting_interface_requires_separate_audit",
                        "existing_sha256": sha256(existing_blob),
                    }
                )
                return record, None
        section, section_sha = observable_section(prompt_blob.decode("utf-8"))
        actions, operators = prompt_symbols(section)
        referenced = cross_referenced_prompt_operators(
            prompt_blob.decode("utf-8"), section
        )
        operators = {
            item["signature"]: item for item in [*operators, *referenced]
        }
        operators = [operators[key] for key in sorted(operators)]
        modules = module_inventory(manifest, manifest_path)
        definitions = [
            definition
            for module in modules
            for definition in operator_definitions(head_blob(module["path"]), module)
        ]
        declarations = [
            (module, parse_top_level_surface(head_blob(module["path"])))
            for module in modules
        ]
        constant_names = {
            name for _, surface in declarations for name in surface["constants"]
        }
        variable_names = {
            name for _, surface in declarations for name in surface["variables"]
        }
        required_constants = {
            *contract["constants"],
            *contract.get("exported_constant_substitutions", {}),
        }
        missing_constants = sorted(required_constants - constant_names)
        missing_variables = sorted(set(contract["variables"]) - variable_names)
        if missing_constants:
            raise ValueError("contract_constants_absent_from_closure:" + ",".join(missing_constants))
        if missing_variables:
            raise ValueError("contract_variables_absent_from_closure:" + ",".join(missing_variables))
        expected_entrypoints = {
            (contract.get("init_operator", "Init"), 0),
            (contract.get("next_operator", "Next"), 0),
        }
        prompt_operator_keys = {(item["name"], item["arity"]) for item in operators}
        if not expected_entrypoints.issubset(prompt_operator_keys):
            raise ValueError("prompt_omits_contract_entrypoint")
        symbol_evidence = []
        for kind, symbols in (("action", actions), ("operator", operators)):
            for symbol in symbols:
                matches = [
                    item
                    for item in definitions
                    if item["name"] == symbol["name"] and item["arity"] == symbol["arity"]
                ]
                if len(matches) != 1:
                    reason = "missing" if not matches else "ambiguous"
                    raise ValueError(
                        f"{reason}_{kind}_definition:{symbol['name']}/{symbol['arity']}"
                    )
                symbol_evidence.append({"kind": kind, "signature": symbol["signature"], **matches[0]})
        content = render_interface(
            task_id=task_id,
            manifest_path=manifest_path,
            manifest_blob=manifest_blob,
            prompt_path=prompt_path,
            prompt_blob=prompt_blob,
            section_sha=section_sha,
            contract_path=contract_path,
            contract_blob=contract_blob,
            contract=contract,
            modules=modules,
            actions=actions,
            operators=operators,
            symbol_evidence=symbol_evidence,
        )
        record.update(
            {
                "classification": "automatic_exact",
                "prompt_path": prompt_path,
                "prompt_section_sha256": section_sha,
                "contract_sha256": sha256(contract_blob),
                "module_closure": modules,
                "actions": [item["signature"] for item in actions],
                "operators": [item["signature"] for item in operators],
                "output_sha256": sha256(content),
            }
        )
        return record, content
    except (KeyError, TypeError, ValueError, yaml.YAMLError) as error:
        record.update(
            {
                "classification": "unresolved",
                "reason": str(error) or error.__class__.__name__,
            }
        )
        return record, None


def build_task_local_interface(task_id: str) -> tuple[str, bytes]:
    """Build one interface while allowing only a heading-case worktree edit."""
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", task_id):
        raise ValueError("task_id must be a normalized benchmark identifier")
    paths = head_paths()
    package = f"breadth-tasks/{task_id}"
    manifest_path = f"{package}/breadth-task.yaml"
    contract_path = f"{package}/semantic-contract.yaml"
    for required in (manifest_path, contract_path):
        if required not in paths:
            raise ValueError(f"{task_id}: committed input is missing: {required}")
    manifest = yaml.safe_load(head_blob(manifest_path).decode("utf-8"))
    prompt_path = resolve_head_path(f"{package}/{manifest['prompt_path']}", paths)
    committed_prompt = head_blob(prompt_path)
    worktree_prompt = (ROOT / prompt_path).read_bytes()
    normalized_prompt = committed_prompt.replace(
        b"## Observable interface\n", b"## Observable Interface\n"
    )
    if worktree_prompt not in (committed_prompt, normalized_prompt):
        raise ValueError(
            f"{task_id}: task-local mode permits only Observable Interface heading case normalization"
        )
    record, content = task_record(
        task_id,
        paths,
        prompt_blob_override=worktree_prompt,
    )
    if record.get("classification") != "automatic_exact" or content is None:
        raise ValueError(
            f"{task_id}: interface generation failed closed: {record.get('reason')}"
        )
    return f"{package}/observable-interface.yaml", content


def build() -> tuple[dict[str, Any], dict[str, bytes]]:
    paths = head_paths()
    task_ids = sorted(
        Path(path).parent.name
        for path in paths
        if path.startswith("breadth-tasks/") and path.endswith("/semantic-contract.yaml")
    )
    records = []
    outputs = {}
    for task_id in task_ids:
        record, content = task_record(task_id, paths)
        records.append(record)
        if content is not None:
            outputs[record["output_path"]] = content
    counts = Counter(item["classification"] for item in records)
    reasons = Counter(
        item["reason"].split(":", 1)[0]
        for item in records
        if item["classification"] == "unresolved"
    )
    audit = {
        "schema_version": "1.0",
        "audit_version": "observable-interface-generation-v1",
        "generated_at": GENERATED_AT,
        "policy": {
            "inputs": "committed HEAD semantic contracts, manifests, prompts, and pinned module closure",
            "constants_variables": "copied exactly from semantic-contract.yaml",
            "actions_operators": "explicitly classified prompt Observable Interface symbols only",
            "source_check": "unique name and arity match in pinned upstream module closure",
            "ambiguity": "fail closed without semantic inference or classification guessing",
        },
        "summary": {
            "semantic_contract_tasks": len(records),
            "automatic_exact": counts["automatic_exact"],
            "preexisting_interface_preserved": counts["preexisting_interface_preserved"],
            "unresolved": counts["unresolved"],
            "unresolved_by_reason": dict(sorted(reasons.items())),
        },
        "tasks": records,
    }
    return audit, outputs


def render_audit(audit: dict[str, Any]) -> bytes:
    return yaml.safe_dump(audit, sort_keys=False, allow_unicode=True).encode("utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument(
        "--task-id",
        help="build only one task-local interface without refreshing the global audit",
    )
    parser.add_argument("--write-interfaces", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--check-interfaces", action="store_true")
    args = parser.parse_args(argv)
    if args.task_id:
        if args.output != OUTPUT or args.write_interfaces or args.check_interfaces:
            raise SystemExit("--task-id cannot be combined with global output options")
        path, content = build_task_local_interface(args.task_id)
        destination = ROOT / path
        if args.check:
            if not destination.is_file() or destination.read_bytes() != content:
                raise SystemExit(f"observable interface is stale: {path}")
            return 0
        destination.write_bytes(content)
        return 0
    audit, outputs = build()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    rendered = render_audit(audit)
    if args.check:
        if output.read_bytes() != rendered:
            raise SystemExit("observable-interface audit is stale")
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(rendered)
    if args.write_interfaces:
        for path, content in outputs.items():
            destination = ROOT / path
            destination.write_bytes(content)
    if args.check_interfaces:
        stale = [
            path
            for path, content in outputs.items()
            if not (ROOT / path).is_file() or (ROOT / path).read_bytes() != content
        ]
        if stale:
            raise SystemExit("stale observable interfaces: " + ", ".join(stale))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
