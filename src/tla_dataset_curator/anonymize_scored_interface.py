"""Replace source state and helper names with deterministic public aliases."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import yaml

from tla_agent_bench.task_package import (
    SOURCE_ADAPTER,
    TASK_INTERFACE,
    TASK_MANIFEST,
    TASK_PROMPT,
)


SIGNATURE = re.compile(
    r"^(?P<name>[A-Za-z][A-Za-z0-9_]*)(?P<parameters>\(.*\))?$"
)
CODE_SPAN = re.compile(r"`([^`\n]+)`")
PUBLIC_BEHAVIOR_NAMES = frozenset({"Init", "Next", "Spec"})


def _signature_alias(value: str, alias: str) -> tuple[str, str]:
    match = SIGNATURE.fullmatch(value)
    if match is None:
        raise ValueError(f"unsupported interface signature: {value}")
    return match.group("name"), alias + (match.group("parameters") or "")


def _replace_code_identifiers(text: str, aliases: dict[str, str]) -> str:
    names = sorted(aliases, key=lambda name: (-len(name), name))
    pattern = re.compile(r"\b(?:" + "|".join(map(re.escape, names)) + r")\b")

    def replace_span(match: re.Match[str]) -> str:
        parts = re.split(r'("[^"]*")', match.group(1))
        body = "".join(
            part
            if part.startswith('"') and part.endswith('"')
            else pattern.sub(lambda item: aliases[item.group(0)], part)
            for part in parts
        )
        return f"`{body}`"

    return CODE_SPAN.sub(replace_span, text)


def _bump_prompt_version(manifest: dict) -> None:
    major, minor = str(manifest["prompt_version"]).split(".", maxsplit=1)
    manifest["prompt_version"] = f"{major}.{int(minor) + 1}"


def anonymize(task_root: Path) -> dict[str, dict[str, str]]:
    interface_path = task_root / TASK_INTERFACE
    manifest_path = task_root / TASK_MANIFEST
    contract_path = task_root / SOURCE_ADAPTER
    prompt_path = task_root / TASK_PROMPT

    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    contract = yaml.safe_load(contract_path.read_text(encoding="utf-8"))
    if contract.get("source_variables"):
        raise ValueError(f"task already has source variable aliases: {task_root}")
    if interface_path.is_file():
        record = yaml.safe_load(interface_path.read_text(encoding="utf-8"))
        interface = record["interface"]
        variable_names = list(interface.get("variables", []))
        action_signatures = list(interface.get("actions", []))
        operator_signatures = list(interface.get("operators", []))
    else:
        record = None
        observable = manifest["observable"]
        variable_names = [item["name"] for item in observable["variables"]]
        action_signatures = [
            item["name"]
            + (
                "(" + ", ".join(item.get("parameters", [])) + ")"
                if item.get("parameters")
                else ""
            )
            for item in observable.get("actions", [])
        ]
        operator_signatures = list(observable.get("required_operators", []))

    variable_aliases = {
        name: f"V{index}" for index, name in enumerate(variable_names, start=1)
    }
    action_aliases: dict[str, str] = {}
    rendered_actions: list[str] = []
    next_action_alias = 1
    for value in action_signatures:
        match = SIGNATURE.fullmatch(value)
        if match is None:
            raise ValueError(f"unsupported action signature: {value}")
        name = match.group("name")
        if name in PUBLIC_BEHAVIOR_NAMES:
            rendered_actions.append(value)
            continue
        alias = f"A{next_action_alias}"
        next_action_alias += 1
        _, rendered = _signature_alias(value, alias)
        action_aliases[name] = alias
        rendered_actions.append(rendered)

    operator_aliases: dict[str, str] = {}
    rendered_operators: list[str] = []
    next_alias = 1
    for value in operator_signatures:
        match = SIGNATURE.fullmatch(value)
        if match is None:
            raise ValueError(f"unsupported operator signature: {value}")
        name = match.group("name")
        if name in PUBLIC_BEHAVIOR_NAMES:
            rendered_operators.append(value)
            continue
        if name in action_aliases:
            operator_aliases[name] = action_aliases[name]
            rendered_operators.append(
                action_aliases[name] + (match.group("parameters") or "")
            )
            continue
        alias = f"O{next_alias}"
        next_alias += 1
        operator_aliases[name] = alias
        rendered_operators.append(alias + (match.group("parameters") or ""))

    if record is not None:
        interface["variables"] = list(variable_aliases.values())
        interface["actions"] = rendered_actions
        interface["operators"] = rendered_operators
        interface_path.write_text(
            yaml.safe_dump(record, sort_keys=False, width=100),
            encoding="utf-8",
        )
    else:
        for item in manifest["observable"]["variables"]:
            item["name"] = variable_aliases[item["name"]]
        for item in manifest["observable"].get("actions", []):
            item["name"] = action_aliases[item["name"]]
        manifest["observable"]["required_operators"] = [
            operator_aliases.get(name, name)
            for name in manifest["observable"].get("required_operators", [])
        ]

    source_variables = {
        source: variable_aliases[source] for source in contract["variables"]
    }
    contract["variables"] = list(variable_aliases.values())
    contract["source_variables"] = source_variables
    contract["source_actions"] = action_aliases
    contract["source_operators"] = operator_aliases
    contract_path.write_text(
        yaml.safe_dump(contract, sort_keys=False, width=100),
        encoding="utf-8",
    )

    aliases = {**variable_aliases, **operator_aliases, **action_aliases}
    prompt = prompt_path.read_text(encoding="utf-8")
    prompt = re.sub(r"\n## Source record\s*\n.*\Z", "\n", prompt, flags=re.DOTALL)
    prompt = prompt.replace("direct TLA+ or PlusCal", "direct TLA+")
    prompt = prompt.replace("direct-TLA+ or PlusCal", "direct-TLA+")
    prompt = prompt.replace("TLA+ or PlusCal", "TLA+")
    prompt = _replace_code_identifiers(prompt, aliases)
    prompt_path.write_text(prompt, encoding="utf-8")

    _bump_prompt_version(manifest)
    manifest_path.write_text(
        yaml.safe_dump(manifest, sort_keys=False, width=100),
        encoding="utf-8",
    )
    return {
        "variables": variable_aliases,
        "actions": action_aliases,
        "operators": operator_aliases,
    }


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("task", type=Path, nargs="+")


def run(args: argparse.Namespace) -> int:
    for task_root in args.task:
        aliases = anonymize(task_root)
        print(f"{task_root}: {aliases}")
    return 0
