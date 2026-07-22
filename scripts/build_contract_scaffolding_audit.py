#!/usr/bin/env python3
"""Audit root declarations against prompt observable-interface mentions."""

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
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.breadth import BreadthFileRole, BreadthTask  # noqa: E402


SLATE_PATH = "registry/scored-slate.yaml"
OUTPUT = ROOT / "registry" / "contract-scaffolding-audit.yaml"
GENERATED_AT = "2026-07-21"
EXPECTED_TASKS = 150
CLASS_ORDER = (
    "high_confidence_declared_surface",
    "partial_declared_surface_mentions",
    "no_declared_surface_mentions",
    "empty_top_level_surface",
    "unsupported_parser_case",
)
MODULE_HEADER = re.compile(
    r"^\s*-{4,}\s*MODULE\s+([A-Za-z][A-Za-z0-9_]*)\s*-{4,}\s*$"
)
MODULE_END = re.compile(r"^\s*={4,}\s*$")
DECLARATION = re.compile(r"^\s*(CONSTANTS?|VARIABLES?)\b(.*)$")
DECLARATION_ITEM = re.compile(
    r"^((?:[A-Za-z_][A-Za-z0-9_]*|[0-9]+[A-Za-z_][A-Za-z0-9_]*))"
    r"(?:\s*\(([^()]*)\))?$"
)
HEADING = re.compile(r"(?m)^##\s+(.+?)\s*$")
IDENTIFIER = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"(?:[A-Za-z_][A-Za-z0-9_]*|[0-9]+[A-Za-z_][A-Za-z0-9_]*)"
)


def _git_head_paths() -> set[str]:
    result = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "HEAD"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    return set(result.stdout.splitlines())


def _git_head_blob(relative: str) -> bytes:
    return subprocess.run(
        ["git", "show", f"HEAD:{relative}"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    ).stdout


def _yaml_blob(relative: str) -> dict[str, Any]:
    payload = yaml.safe_load(_git_head_blob(relative).decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected YAML mapping at HEAD:{relative}")
    return payload


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _resolve_head_path(desired: str, head_paths: set[str]) -> tuple[str, bool]:
    if desired in head_paths:
        return desired, False
    matches = sorted(path for path in head_paths if path.casefold() == desired.casefold())
    if len(matches) != 1:
        raise ValueError(f"cannot uniquely resolve committed path {desired!r}")
    return matches[0], True


def _strip_comments_and_strings(text: str) -> str:
    """Blank TLA+ comments and strings while preserving line structure."""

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


def _split_declaration_items(text: str) -> list[str]:
    items: list[str] = []
    start = 0
    depth = 0
    for index, char in enumerate(text):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                raise ValueError("unbalanced closing parenthesis")
        elif char == "," and depth == 0:
            items.append(text[start:index].strip())
            start = index + 1
    if depth:
        raise ValueError("unbalanced declaration parentheses")
    tail = text[start:].strip()
    if tail:
        items.append(tail)
    return items


def parse_top_level_surface(source: bytes) -> dict[str, Any]:
    """Parse the outer module name and top-level CONSTANT/VARIABLE names."""

    stripped = _strip_comments_and_strings(source.decode("utf-8"))
    lines = stripped.splitlines()
    module_name: str | None = None
    depth = 0
    constants: list[str] = []
    variables: list[str] = []
    issues: list[str] = []
    index = 0
    saw_outer_end = False

    while index < len(lines):
        line = lines[index]
        header = MODULE_HEADER.match(line)
        if header:
            if depth == 0:
                if module_name is not None:
                    issues.append("multiple_outer_module_headers")
                else:
                    module_name = header.group(1)
            depth += 1
            index += 1
            continue
        if MODULE_END.match(line):
            if depth == 0:
                issues.append("module_terminator_before_header")
            else:
                depth -= 1
                if depth == 0:
                    saw_outer_end = True
                    break
            index += 1
            continue
        if depth != 1:
            index += 1
            continue

        declaration = DECLARATION.match(line)
        if declaration is None:
            index += 1
            continue
        kind = declaration.group(1)
        chunks = [declaration.group(2)]
        while True:
            joined = " ".join(chunk.strip() for chunk in chunks).strip()
            if joined and not joined.rstrip().endswith(","):
                try:
                    _split_declaration_items(joined)
                except ValueError:
                    pass
                else:
                    break
            index += 1
            if index >= len(lines):
                issues.append("unterminated_declaration")
                break
            if MODULE_END.match(lines[index]) or MODULE_HEADER.match(lines[index]):
                issues.append("unterminated_declaration")
                break
            chunks.append(lines[index])
        joined = " ".join(chunk.strip() for chunk in chunks).strip()
        try:
            raw_items = _split_declaration_items(joined)
        except ValueError:
            issues.append("unsupported_declaration_syntax")
            raw_items = []
        target = constants if kind.startswith("CONSTANT") else variables
        for raw in raw_items:
            match = DECLARATION_ITEM.fullmatch(raw)
            if match is None:
                issues.append("unsupported_declaration_syntax")
                continue
            if kind.startswith("VARIABLE") and match.group(2) is not None:
                issues.append("parameterized_variable_declaration")
                continue
            target.append(match.group(1))
        index += 1

    if module_name is None:
        issues.append("outer_module_header_not_found")
    if module_name is not None and not saw_outer_end:
        issues.append("outer_module_terminator_not_found")
    if len(constants) != len(set(constants)) or len(variables) != len(set(variables)):
        issues.append("duplicate_declaration")
    overlap = set(constants).intersection(variables)
    if overlap:
        issues.append("constant_variable_name_overlap")
    return {
        "supported": not issues,
        "issues": sorted(set(issues)),
        "module_name": module_name,
        "constants": sorted(set(constants)),
        "variables": sorted(set(variables)),
    }


def parse_observable_interface(prompt: bytes) -> dict[str, Any]:
    text = prompt.decode("utf-8")
    headings = list(HEADING.finditer(text))
    matches = [
        (index, match)
        for index, match in enumerate(headings)
        if match.group(1).strip().casefold() == "observable interface"
    ]
    if len(matches) != 1:
        return {
            "supported": False,
            "issues": ["observable_interface_section_count_not_one"],
            "identifiers": [],
        }
    index, match = matches[0]
    end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
    section = text[match.end() : end]
    return {
        "supported": True,
        "issues": [],
        "identifiers": sorted(set(IDENTIFIER.findall(section))),
    }


def _classification(
    surface: dict[str, Any],
    prompt: dict[str, Any],
    missing_constants: list[str],
    missing_variables: list[str],
    mentioned_constants: list[str],
    mentioned_variables: list[str],
) -> str:
    if not surface["supported"] or not prompt["supported"]:
        return "unsupported_parser_case"
    total = len(surface["constants"]) + len(surface["variables"])
    if total == 0:
        return "empty_top_level_surface"
    if not missing_constants and not missing_variables:
        return "high_confidence_declared_surface"
    if mentioned_constants or mentioned_variables:
        return "partial_declared_surface_mentions"
    return "no_declared_surface_mentions"


def _record(slate_record: dict[str, Any], head_paths: set[str]) -> dict[str, Any]:
    task_id = slate_record["task_id"]
    manifest_path = slate_record["manifest_path"]
    if manifest_path not in head_paths:
        raise ValueError(f"{task_id}: manifest is not committed at HEAD")
    task = BreadthTask.model_validate(_yaml_blob(manifest_path))
    package = Path(manifest_path).parent
    roots = [
        item
        for item in task.local_files
        if item.source_id == "primary"
        and item.role == BreadthFileRole.ROOT
        and item.upstream_path == task.source.root
    ]
    if len(roots) != 1:
        raise ValueError(f"{task_id}: expected exactly one imported root")
    root = roots[0]
    root_path = (package / root.local_path).as_posix()
    if root_path not in head_paths:
        raise ValueError(f"{task_id}: root is not committed at HEAD")
    source = _git_head_blob(root_path)
    if _sha256(source) != root.sha256:
        raise ValueError(f"{task_id}: committed root hash differs from manifest")
    declared_prompt_path = (package / task.prompt_path).as_posix()
    prompt_path, prompt_case_mismatch = _resolve_head_path(
        declared_prompt_path,
        head_paths,
    )
    prompt_blob = _git_head_blob(prompt_path)
    semantic_contract_path = (package / "semantic-contract.yaml").as_posix()
    semantic_contract_present = semantic_contract_path in head_paths

    surface = parse_top_level_surface(source)
    prompt = parse_observable_interface(prompt_blob)
    mentions = set(prompt["identifiers"])
    mentioned_constants = sorted(set(surface["constants"]).intersection(mentions))
    mentioned_variables = sorted(set(surface["variables"]).intersection(mentions))
    missing_constants = sorted(set(surface["constants"]).difference(mentions))
    missing_variables = sorted(set(surface["variables"]).difference(mentions))
    classification = _classification(
        surface,
        prompt,
        missing_constants,
        missing_variables,
        mentioned_constants,
        mentioned_variables,
    )
    parser_issues = sorted(set(surface["issues"] + prompt["issues"]))
    return {
        "task_id": task_id,
        "domain": task.domain.value,
        "category": task.category.value,
        "manifest_path": manifest_path,
        "root": {
            "upstream_path": task.source.root,
            "local_path": root_path,
            "sha256": root.sha256,
            "module_name": surface["module_name"],
        },
        "parser": {
            "supported": not parser_issues,
            "issues": parser_issues,
        },
        "declared_surface": {
            "constants": surface["constants"],
            "variables": surface["variables"],
        },
        "observable_interface_mentions": {
            "prompt_path": prompt_path,
            "manifest_path_case_mismatch": prompt_case_mismatch,
            "identifiers": prompt["identifiers"],
            "mentioned_constants": mentioned_constants,
            "mentioned_variables": mentioned_variables,
            "missing_constants": missing_constants,
            "missing_variables": missing_variables,
            "coverage": {
                "mentioned": len(mentioned_constants) + len(mentioned_variables),
                "declared": len(surface["constants"]) + len(surface["variables"]),
            },
        },
        "classification": classification,
        "semantic_contract_evidence": {
            "present": semantic_contract_present,
            "path": semantic_contract_path if semantic_contract_present else None,
        },
        "non_claim": (
            "Syntactic declaration-mention comparison only; this record is not a "
            "semantic contract, configuration, or difficulty assessment."
        ),
    }


def validate_audit(data: dict[str, Any]) -> None:
    records = data["tasks"]
    task_ids = [record["task_id"] for record in records]
    if len(records) != EXPECTED_TASKS:
        raise ValueError(f"expected {EXPECTED_TASKS} audit records")
    if task_ids != sorted(task_ids) or len(task_ids) != len(set(task_ids)):
        raise ValueError("audit records must be uniquely sorted")
    classes = Counter(record["classification"] for record in records)
    supported = sum(record["parser"]["supported"] for record in records)
    contract_count = sum(
        record["semantic_contract_evidence"]["present"] for record in records
    )
    high_confidence_without_contract = sum(
        record["classification"] == "high_confidence_declared_surface"
        and not record["semantic_contract_evidence"]["present"]
        for record in records
    )
    summary = {
        "tasks": len(records),
        "parser_supported": supported,
        "parser_unsupported": len(records) - supported,
        "semantic_contract_present": contract_count,
        "remaining_without_contract": len(records) - contract_count,
        "high_confidence_without_contract": high_confidence_without_contract,
        "by_classification": {
            label: classes[label] for label in CLASS_ORDER if classes[label]
        },
    }
    if data["summary"] != summary:
        raise ValueError("audit summary does not match task records")


def build_audit() -> dict[str, Any]:
    head_paths = _git_head_paths()
    if SLATE_PATH not in head_paths:
        raise ValueError("scored slate is not committed at HEAD")
    slate_blob = _git_head_blob(SLATE_PATH)
    slate = yaml.safe_load(slate_blob.decode("utf-8"))
    records = [
        _record(record, head_paths)
        for record in sorted(slate["tasks"], key=lambda item: item["task_id"])
    ]
    classes = Counter(record["classification"] for record in records)
    supported = sum(record["parser"]["supported"] for record in records)
    contract_count = sum(
        record["semantic_contract_evidence"]["present"] for record in records
    )
    high_confidence_without_contract = sum(
        record["classification"] == "high_confidence_declared_surface"
        and not record["semantic_contract_evidence"]["present"]
        for record in records
    )
    data = {
        "schema_version": "1.0",
        "audit_version": "contract-scaffolding-surface-150-v1",
        "generated_at": GENERATED_AT,
        "source_slate": {
            "path": SLATE_PATH,
            "sha256": _sha256(slate_blob),
            "slate_version": slate["slate_version"],
        },
        "policy": {
            "basis": (
                "Committed HEAD bytes of each imported root and structured prompt "
                "Observable Interface section."
            ),
            "high_confidence_definition": (
                "The parser supports both inputs and every top-level constant and "
                "variable declared by the root module is mentioned verbatim in the "
                "Observable Interface section."
            ),
            "non_claim": (
                "The audit does not generate or validate semantic contracts or "
                "configs, inspect transition logic, or estimate difficulty."
            ),
        },
        "summary": {
            "tasks": len(records),
            "parser_supported": supported,
            "parser_unsupported": len(records) - supported,
            "semantic_contract_present": contract_count,
            "remaining_without_contract": len(records) - contract_count,
            "high_confidence_without_contract": high_confidence_without_contract,
            "by_classification": {
                label: classes[label] for label in CLASS_ORDER if classes[label]
            },
        },
        "tasks": records,
    }
    validate_audit(data)
    return data


def render_audit(data: dict[str, Any]) -> str:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)
    rendered = render_audit(build_audit())
    if args.check:
        if (
            not args.output.is_file()
            or args.output.read_text(encoding="utf-8") != rendered
        ):
            print(
                f"contract-scaffolding audit drift: regenerate {args.output}",
                file=sys.stderr,
            )
            return 1
        print(f"contract-scaffolding audit is current: {args.output}")
        return 0
    args.output.write_text(rendered, encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
