#!/usr/bin/env python3
"""Audit configured upstream correctness properties for the scored slate."""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
SLATE = "registry/scored-slate.yaml"
DEFAULT_OUTPUT = ROOT / "registry" / "upstream-property-audit-v1.yaml"
EXPECTED_TASKS = 150

DIRECTIVE = re.compile(
    r"^\s*(CONSTANTS?|SPECIFICATION|INIT|NEXT|INVARIANTS?|PROPERTY|PROPERTIES|"
    r"CONSTRAINTS?|ACTION_CONSTRAINTS?|VIEW|SYMMETRY|ALIAS|CHECK_DEADLOCK)\b(.*)$",
    re.IGNORECASE,
)
IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
PROPERTY_DIRECTIVES = {
    "INVARIANT": "invariant",
    "INVARIANTS": "invariant",
    "PROPERTY": "property",
    "PROPERTIES": "property",
}
TYPE_ONLY = re.compile(
    r"^(?:[A-Za-z0-9_]*Type(?:OK|Ok|Inv|Invariant|Correct|Correctness|Safe)"
    r"[A-Za-z0-9_]*|"
    r"Type|[A-Za-z0-9_]*Types(?:OK|Ok)|[A-Za-z0-9_]*TypingInvariant|"
    r"[A-Za-z0-9_]*WellTyped)$"
)


def git_blob(relative: str) -> bytes:
    result = subprocess.run(
        ["git", "show", f"HEAD:{relative}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    return result.stdout


def load_yaml_blob(relative: str) -> dict[str, Any]:
    value = yaml.safe_load(git_blob(relative).decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected YAML mapping: {relative}")
    return value


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def strip_config_comments_and_strings(text: str) -> str:
    """Blank nested comments and strings while preserving line boundaries."""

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
        elif pair == r"\*":
            newline = text.find("\n", index)
            if newline < 0:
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
    if block_depth:
        raise ValueError("unterminated block comment in TLC config")
    if in_string:
        raise ValueError("unterminated string in TLC config")
    return "".join(output)


def parse_config_properties(text: str) -> dict[str, Any]:
    """Extract simple operator names from TLC property directive blocks.

    TLC configurations name invariants and temporal properties with bare
    identifiers. The parser deliberately rejects any other token instead of
    guessing where a malformed or unsupported block ends.
    """

    names: list[dict[str, str]] = []
    errors: list[str] = []
    current_kind: str | None = None

    try:
        clean_text = strip_config_comments_and_strings(text)
    except ValueError as error:
        return {"configured": [], "parse_errors": [str(error)]}
    for line_number, raw_line in enumerate(clean_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        match = DIRECTIVE.match(line)
        if match:
            keyword = match.group(1).upper()
            current_kind = PROPERTY_DIRECTIVES.get(keyword)
            remainder = match.group(2).strip()
            if current_kind and remainder:
                for token in remainder.split():
                    if IDENTIFIER.fullmatch(token):
                        names.append({"kind": current_kind, "name": token})
                    else:
                        errors.append(
                            f"line {line_number}: unsupported property token {token!r}"
                        )
            continue
        if current_kind is None:
            continue
        for token in line.split():
            if IDENTIFIER.fullmatch(token):
                names.append({"kind": current_kind, "name": token})
            else:
                errors.append(
                    f"line {line_number}: unsupported property token {token!r}"
                )

    unique: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for item in names:
        key = (item["kind"], item["name"])
        if key not in seen:
            unique.append(item)
            seen.add(key)
    return {"configured": unique, "parse_errors": errors}


def is_type_only(name: str) -> bool:
    return TYPE_ONLY.fullmatch(name) is not None


def task_record(slate_item: dict[str, Any]) -> dict[str, Any]:
    task_id = slate_item["task_id"]
    manifest_path = slate_item["manifest_path"]
    manifest = load_yaml_blob(manifest_path)
    if manifest.get("task_id") != task_id:
        raise ValueError(f"{task_id}: manifest task ID mismatch")

    local_files = manifest.get("local_files", [])
    by_upstream = {
        (item.get("source_id", "primary"), item["upstream_path"]): item
        for item in local_files
        if item.get("role") == "config"
    }
    configs: list[dict[str, Any]] = []
    missing: list[str] = []
    configured_names: list[dict[str, str]] = []
    parse_errors: list[str] = []

    for upstream_path in manifest["source"].get("configs", []):
        local = by_upstream.get(("primary", upstream_path))
        if local is None:
            missing.append(upstream_path)
            continue
        local_path = f"{Path(manifest_path).parent.as_posix()}/{local['local_path']}"
        content = git_blob(local_path)
        parsed = parse_config_properties(content.decode("utf-8"))
        configs.append(
            {
                "upstream_path": upstream_path,
                "local_path": local_path,
                "sha256": sha256(content),
                **parsed,
            }
        )
        configured_names.extend(parsed["configured"])
        parse_errors.extend(
            f"{upstream_path}: {error}" for error in parsed["parse_errors"]
        )

    meaningful = sorted(
        {
            item["name"]
            for item in configured_names
            if not is_type_only(item["name"])
        },
        key=lambda value: (value.casefold(), value),
    )
    type_only = sorted(
        {item["name"] for item in configured_names if is_type_only(item["name"])},
        key=lambda value: (value.casefold(), value),
    )

    if missing or not manifest["source"].get("configs"):
        classification = "missing_imported_config"
        reason = "No complete imported upstream TLC configuration is available."
    elif parse_errors and not meaningful:
        classification = "unresolved_config_syntax"
        reason = "Property directives could not be classified without guessing."
    elif meaningful:
        classification = "meaningful_property_configured"
        reason = "At least one configured invariant or temporal property is not type-only."
    elif type_only:
        classification = "type_only_configured"
        reason = "Every configured invariant or temporal property is type-only."
    else:
        classification = "no_property_directive"
        reason = "The imported configs contain no INVARIANT or PROPERTY directive."

    return {
        "task_id": task_id,
        "domain": slate_item["domain"],
        "category": slate_item["category"],
        "manifest_path": manifest_path,
        "classification": classification,
        "meaningful_property_names": meaningful,
        "type_only_property_names": type_only,
        "missing_config_paths": missing,
        "parse_errors": parse_errors,
        "configs": configs,
        "reason": reason,
    }


def build(*, generated_at: str) -> dict[str, Any]:
    slate = load_yaml_blob(SLATE)
    items = slate.get("tasks")
    if not isinstance(items, list) or len(items) != EXPECTED_TASKS:
        raise ValueError(f"expected {EXPECTED_TASKS} scored tasks")
    records = [task_record(item) for item in items]
    counts = Counter(record["classification"] for record in records)
    by_domain: dict[str, Counter[str]] = defaultdict(Counter)
    by_category: dict[str, Counter[str]] = defaultdict(Counter)
    for record in records:
        by_domain[record["domain"]][record["classification"]] += 1
        by_category[record["category"]][record["classification"]] += 1

    blockers = [
        record["task_id"]
        for record in records
        if record["classification"] != "meaningful_property_configured"
    ]
    return {
        "schema_version": "1.0",
        "audit_version": "upstream-property-audit-v1",
        "generated_at": generated_at,
        "source_slate": {
            "path": SLATE,
            "slate_version": slate["slate_version"],
            "tasks": len(records),
        },
        "policy": {
            "admission_rules": "docs/SOURCE-ADMISSION.md",
            "type_checking_alone_is_not_meaningful": True,
            "specification_and_deadlock_directives_do_not_count": True,
            "automatic_screen_is_not_final_human_admission": True,
            "unknown_syntax_fails_closed": True,
        },
        "summary": {
            "tasks": len(records),
            "by_classification": dict(sorted(counts.items())),
            "by_domain": {
                key: dict(sorted(value.items())) for key, value in sorted(by_domain.items())
            },
            "by_category": {
                key: dict(sorted(value.items()))
                for key, value in sorted(by_category.items())
            },
            "tasks_requiring_manual_or_replacement_review": len(blockers),
            "review_task_ids": blockers,
        },
        "tasks": records,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--generated-at", default=date.today().isoformat())
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    result = build(generated_at=args.generated_at)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        yaml.safe_dump(result, sort_keys=False, width=100),
        encoding="utf-8",
    )
    print(
        f"wrote {args.output}: {result['summary']['by_classification']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
