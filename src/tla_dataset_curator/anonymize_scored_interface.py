"""Replace source state and helper names with deterministic public aliases."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import yaml

from tla_agent_bench.models import InterfaceRecord
from tla_agent_bench.task_package import (
    BEHAVIOR_CONFIG,
    SOURCE_ADAPTER,
    TASK_CONFIGURATIONS,
    TASK_INTERFACE,
    TASK_PROMPT,
)


SIGNATURE = re.compile(
    r"^(?P<name>[A-Za-z][A-Za-z0-9_]*)(?P<parameters>\(.*\))?$"
)
CODE_SPAN = re.compile(r"`([^`]+)`")
OBSERVABLE_SECTION = re.compile(
    r"^## Observable Interface[ \t]*\n.*?(?=^## Deliverables[ \t]*$)",
    flags=re.DOTALL | re.IGNORECASE | re.MULTILINE,
)
INTERFACE_FIELDS = (
    ("constants", "Constants"),
    ("variables", "Variables"),
    ("actions", "Actions"),
    ("operators", "Operators"),
)
PUBLIC_BEHAVIOR_NAMES = frozenset({"Init", "Next", "Spec"})
TLA_IDENTIFIER = re.compile(r"\b[A-Za-z][A-Za-z0-9_]*\b")
CONFIG_BINDING_TARGETS = (
    "config_scope_substitutions",
    "exported_operator_substitutions",
    "exported_constant_substitutions",
)
CONFIG_BOUND_NAME = re.compile(r"\b([A-Za-z][A-Za-z0-9_]*)\s*(?:<-|=)")
PUBLIC_CONFIG = TASK_CONFIGURATIONS / "small.cfg"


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


def _interface_fields(interface: dict) -> dict[str, list[str]]:
    """Convert either interface shape to four public lists."""

    if "required_operators" in interface:
        fields = {
            "constants": [],
            "variables": [item["name"] for item in interface.get("variables", [])],
            "actions": [
                item["name"]
                + (
                    "(" + ", ".join(item.get("parameters", [])) + ")"
                    if item.get("parameters")
                    else ""
                )
                for item in interface.get("actions", [])
            ],
            "operators": list(interface.get("required_operators", [])),
        }
    else:
        fields = interface
    normalized: dict[str, list[str]] = {}
    for field, _ in INTERFACE_FIELDS:
        values = fields.get(field, [])
        if not isinstance(values, list) or any(
            not isinstance(value, str) for value in values
        ):
            raise ValueError(f"interface {field} must be a list of strings")
        normalized[field] = list(values)
    return normalized


def _render_observable_section(interface: dict) -> str:
    """Render the public interface as four exact prompt lists."""

    fields = _interface_fields(interface)
    lines = [
        "## Observable Interface",
        "",
        "Expose exactly these required names and signatures.",
        "",
    ]
    for field, label in INTERFACE_FIELDS:
        values = fields[field]
        rendered = ", ".join(f"`{value}`" for value in values) or "none"
        lines.append(f"- {label}: {rendered}")
    lines.extend(("", ""))
    return "\n".join(lines)


def _synchronize_observable_section(prompt: str, interface: dict) -> str:
    """Replace the prompt interface with the derived public interface."""

    replaced, count = OBSERVABLE_SECTION.subn(
        _render_observable_section(interface), prompt, count=1
    )
    if count != 1:
        raise ValueError("prompt must contain one Observable Interface section")
    return replaced


def _read_interface(interface_path: Path) -> dict:
    """Read the public interface."""

    if not interface_path.is_file():
        raise ValueError("task has no public interface")
    payload = yaml.safe_load(interface_path.read_text(encoding="utf-8"))
    return InterfaceRecord.model_validate(payload).model_dump(
        mode="json", exclude_defaults=True
    )


def _split_signatures(value: str) -> list[str]:
    """Split a code span at commas that are outside a parameter list."""

    parts: list[str] = []
    start = 0
    depth = 0
    for index, character in enumerate(value):
        if character == "(":
            depth += 1
        elif character == ")":
            depth = max(0, depth - 1)
        elif character == "," and depth == 0:
            parts.append(value[start:index].strip())
            start = index + 1
    parts.append(value[start:].strip())
    return [part for part in parts if part]


def _normalized_signature(value: str) -> str:
    """Remove insignificant white space from a public signature."""

    return re.sub(r"\s+", "", value)


def _canonical_prompt_fields(section: str) -> dict[str, list[str]] | None:
    """Read the deterministic four-list prompt format when it is present."""

    canonical_intro = "Expose exactly these required names and signatures."
    if canonical_intro.casefold() not in section.casefold():
        return None
    labels = "|".join(label for _, label in INTERFACE_FIELDS)
    matches = re.findall(
        rf"^- (?P<label>{labels}):[ \t]*(?P<value>.*)$",
        section,
        flags=re.IGNORECASE | re.MULTILINE,
    )
    if len(matches) != len(INTERFACE_FIELDS):
        raise ValueError(
            "invalid public interface: the exact interface must have four lists"
        )
    field_for_label = {label.casefold(): field for field, label in INTERFACE_FIELDS}
    fields: dict[str, list[str]] = {}
    for label, value in matches:
        field = field_for_label[label.casefold()]
        if field in fields:
            raise ValueError(
                f"invalid public interface: the {field} list occurs more than once"
            )
        spans = CODE_SPAN.findall(value)
        if value.strip().casefold() == "none":
            fields[field] = []
        elif spans:
            rendered = ", ".join(f"`{span}`" for span in spans)
            if value.strip() != rendered:
                raise ValueError(
                    f"invalid public interface: the {field} list has extra text"
                )
            fields[field] = spans
        else:
            raise ValueError(
                f"invalid public interface: the {field} list has no code spans"
            )
    return fields


def _validate_interface_coverage(section: str, interface: dict) -> None:
    """Check that the observable section names each required public item."""

    expected = _interface_fields(interface)
    canonical = _canonical_prompt_fields(section)
    if canonical is not None:
        mismatched = [
            field
            for field, _ in INTERFACE_FIELDS
            if [_normalized_signature(item) for item in canonical[field]]
            != [_normalized_signature(item) for item in expected[field]]
        ]
        if mismatched:
            raise ValueError(
                "invalid public interface: exact lists disagree for "
                + ", ".join(mismatched)
            )
        return

    # Legacy prompts do not use one machine-readable list format. Compare the
    # exact normalized sets. A curator repair converts the section to the
    # canonical format. The gate can then compare order as well.
    mentioned = {
        _normalized_signature(item)
        for span in CODE_SPAN.findall(section)
        for item in _split_signatures(span)
    }
    expected_items = {
        _normalized_signature(item)
        for field, _ in INTERFACE_FIELDS
        for item in expected[field]
    }
    missing_count = len(expected_items - mentioned)
    extra_count = len(mentioned - expected_items)
    if missing_count or extra_count:
        raise ValueError(
            "invalid public interface: the observable section has "
            f"{missing_count} missing and {extra_count} extra item(s)"
        )


def _without_parameters(value: str) -> str:
    """Remove signature parameter text from an observable code span."""

    result: list[str] = []
    depth = 0
    for character in value:
        if character == "(":
            depth += 1
        elif character == ")":
            depth = max(0, depth - 1)
        elif depth == 0:
            result.append(character)
    return "".join(result)


def _alias_leak_count(
    prompt: str, aliases: dict[str, str], *, ignore_parameters: bool = False
) -> int:
    """Count private source alias occurrences without returning their names."""

    private_names = sorted(
        (source for source, public in aliases.items() if source != public),
        key=lambda name: (-len(name), name),
    )
    if not private_names:
        return 0
    pattern = re.compile(
        r"\b(?:" + "|".join(map(re.escape, private_names)) + r")\b"
    )
    count = 0
    for match in CODE_SPAN.finditer(prompt):
        value = match.group(1)
        if ignore_parameters:
            value = _without_parameters(value)
        parts = re.split(r'("[^"]*")', value)
        count += sum(
            len(pattern.findall(part))
            for part in parts
            if not (part.startswith('"') and part.endswith('"'))
        )
    return count


def _source_name_leak_count(
    prompt: str,
    interface: dict,
    source_names: frozenset[str],
) -> int:
    """Count private source declaration names in prompt code spans."""

    public_names = {
        SIGNATURE.fullmatch(item).group("name")
        for values in _interface_fields(interface).values()
        for item in values
        if SIGNATURE.fullmatch(item) is not None
    }
    private_names = source_names - public_names
    if not private_names:
        return 0
    section_match = OBSERVABLE_SECTION.search(prompt)
    outside = (
        prompt
        if section_match is None
        else prompt[: section_match.start()] + prompt[section_match.end() :]
    )
    count = 0
    for span in CODE_SPAN.findall(outside):
        for part in re.split(r'("[^"]*")', span):
            if part.startswith('"') and part.endswith('"'):
                continue
            signatures = _split_signatures(part)
            for value in signatures:
                match = SIGNATURE.fullmatch(value)
                names = (
                    (match.group("name"),)
                    if match is not None
                    else tuple(TLA_IDENTIFIER.findall(value))
                )
                count += sum(name in private_names for name in names)
    return count


def alias_config_scope(task_root: Path, contract: dict) -> dict:
    """Name each wrapper-owned configuration operator by its public alias.

    The finite configuration is public input, so it names only public names.
    A scope operator copies a source definition, so it takes the alias of that
    definition. The wrapper owns the name, so the source module is unchanged.
    """

    scope = dict(contract.get("config_scope_operators") or {})
    aliases = {
        name: alias
        for name, alias in dict(contract.get("source_operators") or {}).items()
        if name in scope and name != alias
    }
    if not aliases:
        return contract
    if set(aliases.values()) & (scope.keys() - aliases.keys()):
        raise ValueError("a public alias already names a config scope operator")
    pattern = re.compile(
        r"\b(?:" + "|".join(map(re.escape, sorted(aliases, key=len, reverse=True))) + r")\b"
    )

    def rename(text: str) -> str:
        return pattern.sub(lambda match: aliases[match.group(0)], text)

    contract["config_scope_operators"] = {
        aliases.get(name, name): rename(value) for name, value in scope.items()
    }
    for field in (*CONFIG_BINDING_TARGETS, "config_scope_operator_parameters"):
        bindings = dict(contract.get(field) or {})
        if bindings:
            contract[field] = {
                aliases.get(name, name): aliases.get(value, value)
                if isinstance(value, str)
                else value
                for name, value in bindings.items()
            }
    for path in (task_root / BEHAVIOR_CONFIG, task_root / PUBLIC_CONFIG):
        if path.is_file():
            path.write_text(rename(path.read_text(encoding="utf-8")), encoding="utf-8")
    return contract


def _config_leak_count(task_root: Path, contract: dict) -> int:
    """Count private source names that the public configuration uses.

    A name that the configuration assigns a value to is public, because the
    candidate must declare or define that exact name.
    """

    path = task_root / PUBLIC_CONFIG
    if not path.is_file():
        return 0
    text = re.sub(r"\\\*.*", "", path.read_text(encoding="utf-8"))
    private = {
        name
        for field in ("source_variables", "source_actions", "source_operators")
        for name, alias in dict(contract.get(field) or {}).items()
        if name != alias
    } - set(CONFIG_BOUND_NAME.findall(text))
    return sum(name in private for name in TLA_IDENTIFIER.findall(text))


def _validate_behavior_entry_points(interface: dict, contract: dict) -> None:
    """Require the public interface to expose candidate behavior operators."""

    fields = _interface_fields(interface)
    signatures = set(fields["actions"] + fields["operators"])
    required = (
        str(contract.get("init_operator", "Init")),
        str(contract.get("next_operator", "Next")),
    )
    missing_count = sum(name not in signatures for name in required)
    if missing_count:
        raise ValueError(
            "invalid public interface: the interface omits "
            f"{missing_count} candidate behavior operator(s)"
        )


def validate_public_prompt_interface(
    task_root: Path,
    *,
    source_names: frozenset[str] = frozenset(),
) -> None:
    """Check public interface agreement and reject private source aliases."""

    interface_path = task_root / TASK_INTERFACE
    contract_path = task_root / SOURCE_ADAPTER
    prompt_path = task_root / TASK_PROMPT
    contract = yaml.safe_load(contract_path.read_text(encoding="utf-8"))
    interface = _read_interface(interface_path)
    _validate_behavior_entry_points(interface, contract)
    prompt = prompt_path.read_text(encoding="utf-8")
    section_match = OBSERVABLE_SECTION.search(prompt)
    if section_match is None:
        raise ValueError(
            "invalid public interface: the prompt must contain one observable section"
        )
    _validate_interface_coverage(section_match.group(0), interface)
    aliases = {
        source: public
        for field in ("source_variables", "source_actions", "source_operators")
        for source, public in dict(contract.get(field) or {}).items()
    }
    section_start, section_end = section_match.span()
    leak_count = _alias_leak_count(
        section_match.group(0), aliases, ignore_parameters=True
    )
    leak_count += _alias_leak_count(
        prompt[:section_start] + prompt[section_end:], aliases
    )
    if leak_count:
        raise ValueError(
            "invalid public interface: the prompt contains "
            f"{leak_count} private alias occurrence(s) in code spans"
        )
    config_leak_count = _config_leak_count(task_root, contract)
    if config_leak_count:
        raise ValueError(
            "invalid public interface: the public configuration contains "
            f"{config_leak_count} private source name occurrence(s)"
        )
    source_leak_count = _source_name_leak_count(prompt, interface, source_names)
    if source_leak_count:
        raise ValueError(
            "invalid public interface: the prompt contains "
            f"{source_leak_count} private source declaration occurrence(s) "
            "in code spans"
        )


def repair(task_root: Path) -> dict[str, dict[str, str]]:
    """Repair the prompt of a task that already has public aliases."""

    interface_path = task_root / TASK_INTERFACE
    contract_path = task_root / SOURCE_ADAPTER
    prompt_path = task_root / TASK_PROMPT

    contract = yaml.safe_load(contract_path.read_text(encoding="utf-8"))
    interface = _read_interface(interface_path)
    aliases = {
        "variables": dict(contract.get("source_variables") or {}),
        "actions": dict(contract.get("source_actions") or {}),
        "operators": dict(contract.get("source_operators") or {}),
    }
    old_prompt = prompt_path.read_text(encoding="utf-8")
    flat_aliases = {
        source: public
        for field in aliases.values()
        for source, public in field.items()
    }
    prompt = (
        _replace_code_identifiers(old_prompt, flat_aliases)
        if flat_aliases
        else old_prompt
    )
    prompt = _synchronize_observable_section(prompt, interface)
    if prompt != old_prompt:
        prompt_path.write_text(prompt, encoding="utf-8")
    contract_path.write_text(
        yaml.safe_dump(alias_config_scope(task_root, contract), sort_keys=False),
        encoding="utf-8",
    )
    validate_public_prompt_interface(task_root)
    return aliases


def anonymize(task_root: Path) -> dict[str, dict[str, str]]:
    interface_path = task_root / TASK_INTERFACE
    contract_path = task_root / SOURCE_ADAPTER
    prompt_path = task_root / TASK_PROMPT

    contract = yaml.safe_load(contract_path.read_text(encoding="utf-8"))
    if any(
        contract.get(field)
        for field in ("source_variables", "source_actions", "source_operators")
    ):
        raise ValueError(f"task already has source variable aliases: {task_root}")
    interface = _read_interface(interface_path)
    variable_names = list(interface.get("variables", []))
    action_signatures = list(interface.get("actions", []))
    operator_signatures = list(interface.get("operators", []))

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

    interface["variables"] = list(variable_aliases.values())
    interface["actions"] = rendered_actions
    interface["operators"] = rendered_operators
    interface = InterfaceRecord.model_validate(interface).model_dump(
        mode="json", exclude_defaults=True
    )
    interface_path.write_text(
        yaml.safe_dump(interface, sort_keys=False, width=100),
        encoding="utf-8",
    )

    source_variables = {
        source: variable_aliases[source] for source in variable_names
    }
    contract["source_variables"] = source_variables
    contract["source_actions"] = action_aliases
    contract["source_operators"] = operator_aliases
    contract = alias_config_scope(task_root, contract)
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
    prompt = _synchronize_observable_section(prompt, interface)
    prompt_path.write_text(prompt, encoding="utf-8")

    validate_public_prompt_interface(task_root)
    return {
        "variables": variable_aliases,
        "actions": action_aliases,
        "operators": operator_aliases,
    }


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("task", type=Path, nargs="+")
    parser.add_argument(
        "--repair",
        action="store_true",
        help="repair prompts that already have a source alias map",
    )


def run(args: argparse.Namespace) -> int:
    for task_root in args.task:
        aliases = repair(task_root) if args.repair else anonymize(task_root)
        print(f"{task_root}: {aliases}")
    return 0
