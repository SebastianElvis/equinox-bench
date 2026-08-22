"""Derive an observable interface for a task package from the pinned source.

The reader takes the semantic graph that SANY builds, so it agrees with the
reference TLA+ front end. It reads no text with a regular expression.

The record names what the pinned source declares:

- every constant and variable of the root module,
- every leaf action that the next-state relation reaches, and
- the operators that the interface contract needs.

Use `--check` to compare a derived record against a committed one instead of
writing it. A curator reviews a new record against the task prompt before the
package keeps it.
"""

from __future__ import annotations

import re
from pathlib import Path
from pathlib import PurePosixPath
from typing import Any

import yaml

from tla.semantics import SemanticsUnavailable, read_module
from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.models import InterfaceRecord
from tla_agent_bench.task_package import SOURCE_ADAPTER, TASK_MANIFEST
from tla_agent_bench.tla.probe import _imported_module_files

# The operators a candidate must expose. `Init`, `Next`, and `Spec` name the
# transition system. `TypeOK` names the type invariant. A task that defines
# none of these keeps the ones the source defines, because this record states
# what the pinned source declares.
INTERFACE_OPERATORS = ("Init", "Next", "Spec", "TypeOK", "Safety")


# A TLC configuration is not a TLA+ module. It has a flat, line-oriented
# grammar, so this reader takes the section keywords directly. The TLA+ source
# itself still goes through SANY.
_CFG_KEYWORD = re.compile(
    r"^(CONSTANTS?|SPECIFICATION|INIT|NEXT|INVARIANTS?|PROPERT(?:Y|IES)|"
    r"CONSTRAINTS?|ACTION_CONSTRAINTS?|VIEW|SYMMETRY|ALIAS|CHECK_DEADLOCK|"
    r"POSTCONDITION)\b",
    re.IGNORECASE,
)
_CFG_CHECKED = re.compile(
    r"^(SPECIFICATION|INIT|NEXT|INVARIANTS?|PROPERT(?:Y|IES))\b",
    re.IGNORECASE,
)
_CFG_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
# A TLA+ name holds letters, digits, and underscores, with at least one
# letter. A PlusCal translation writes `1aMessage` and `_acked`.
_TLA_NAME = re.compile(r"[A-Za-z0-9_]*[A-Za-z][A-Za-z0-9_]*")


def _configured_operators(
    task: Any, package_root: Path
) -> tuple[set[str], set[str]]:
    """Return the observed operators and next-state operators.

    An interface names the behavior and the checks that a run observes.
    """

    names: set[str] = set()
    next_names: set[str] = set()
    for relative in task.source_record.configs:
        path = package_root / "upstream" / relative
        if not path.is_file():
            continue
        collecting = False
        collecting_next = False
        for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw.split("\\*", 1)[0].strip()
            if not line:
                continue
            if _CFG_KEYWORD.match(line):
                collecting = bool(_CFG_CHECKED.match(line))
                collecting_next = line.upper().startswith("NEXT")
                # A keyword may carry its first operand on the same line.
                line = line.split(None, 1)[1].strip() if len(line.split(None, 1)) > 1 else ""
                if not line:
                    continue
            if collecting:
                for token in line.split():
                    if _CFG_NAME.match(token):
                        names.add(token)
                        if collecting_next:
                            next_names.add(token)
    return names, next_names


# `Next` names the whole relation and `Spec` names the behavior. An initial
# predicate and a type invariant state no transition. None of these is an
# action, even though each one reaches or constrains the state.
_NOT_AN_ACTION = frozenset({"Next", "Spec", "Init", "TypeOK"})
# These name the transition system itself, so a scored task publishes them
# under their own names even when it hides every source name.
# `tlacurator anonymize-interface` publishes exactly these three names
# under their own names and aliases every other name. Keep one list, or a
# derived record and an anonymized package disagree about `TypeOK`.
_PUBLIC_BEHAVIOR_NAMES = frozenset({"Init", "Next", "Spec"})

# The PlusCal translator emits `vars` as the tuple of state variables. The
# record already names those variables, so the tuple states nothing more.
_NOT_AN_OPERATOR = frozenset({"vars"})


def _is_declarable(name: str) -> bool:
    """True when a candidate can define this name in its own module.

    SANY reports a definition that an INSTANCE supplies under a qualified
    name such as `API!IsLocalClockWithinDrift`. No module defines that name,
    so an interface may not require it.
    """

    if "!" in name:
        return False
    # SANY also reports an infix or a postfix operator, such as `<:`. A name
    # of that shape is not an identifier, so no interface entry can hold it.
    return bool(_TLA_NAME.fullmatch(name))


def _signature(name: str, parameters: tuple[str, ...]) -> str:
    """Render a name with the parameters that the source wrote."""

    if not parameters:
        return name
    return name + "(" + ", ".join(parameters) + ")"


def _public_aliases(package_root: Path) -> dict[str, dict[str, str]]:
    """Read the source-to-public name map that the behavior contract holds.

    A scored task hides the source names, so the prompt and the interface
    carry an alias such as `A1` instead of `Allocate`. The contract records
    that map, so the derivation applies it and the record stays anonymous.
    """

    contract_path = package_root / SOURCE_ADAPTER
    empty = {"variables": {}, "actions": {}, "operators": {}}
    if not contract_path.is_file():
        return empty
    raw = yaml.safe_load(contract_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return empty
    aliases = {}
    for public_field, contract_field in (
        ("variables", "source_variables"),
        ("actions", "source_actions"),
        ("operators", "source_operators"),
    ):
        entries = raw.get(contract_field) or {}
        if not isinstance(entries, dict):
            raise ValueError(f"{contract_field} must map source names to public names")
        aliases[public_field] = {
            str(source): str(public) for source, public in entries.items()
        }
    return aliases


def _candidate_behavior_operators(package_root: Path) -> set[str]:
    """Read the candidate-side initialization and next-state operators."""

    contract_path = package_root / SOURCE_ADAPTER
    if not contract_path.is_file():
        return set()
    raw = yaml.safe_load(contract_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return set()
    operators = {
        str(raw[field])
        for field in ("init_operator", "next_operator")
        if isinstance(raw.get(field), str) and raw[field]
    }
    overrides = raw.get("nullary_operator_overrides") or {}
    if not isinstance(overrides, dict):
        raise ValueError("nullary_operator_overrides must be a mapping")
    if any(not _is_declarable(name) for name in operators):
        raise ValueError("candidate behavior operators must be identifiers")
    operators.update(
        str(name)
        for name in overrides.values()
        if _is_declarable(str(name))
    )
    return operators


def source_declaration_names(package_root: Path) -> frozenset[str]:
    """Return every source declaration name that SANY resolves for a task."""

    package_root = package_root.resolve()
    task, _ = validate_intake_task(
        package_root / TASK_MANIFEST, package_root=package_root
    )
    module_files = _imported_module_files(task, package_root)
    root_name = PurePosixPath(task.source_record.root).name
    root_path = next(
        (path for path, _ in module_files if path.name == root_name), None
    )
    if root_path is None:
        raise ValueError(f"root module is missing: {task.source_record.root}")
    search_paths = tuple(dict.fromkeys(path.parent for path, _ in module_files))
    semantics = read_module(root_path, search_paths=search_paths)
    return frozenset(
        name
        for module in semantics.modules.values()
        for name in (
            module.name,
            *module.constants,
            *module.variables,
            *module.instance_names,
            *module.statements,
            *(item.name for item in module.definitions),
        )
    )


def derive_interface(package_root: Path) -> tuple[dict[str, Any], list[str]]:
    """Return an interface record and the notes a curator must review."""

    package_root = package_root.resolve()
    task, _ = validate_intake_task(
        package_root / TASK_MANIFEST, package_root=package_root
    )
    # Read the same imported modules that the bounded-execution probe reads, so
    # a derived interface and a recorded run name one set of source files.
    module_files = _imported_module_files(task, package_root)
    root_name = PurePosixPath(task.source_record.root).name
    root_path = next(
        (path for path, _ in module_files if path.name == root_name), None
    )
    if root_path is None:
        raise ValueError(f"root module is missing: {task.source_record.root}")

    search_paths = tuple(dict.fromkeys(path.parent for path, _ in module_files))
    semantics = read_module(root_path, search_paths=search_paths)
    module = semantics.root_module()
    source_modules = {path.stem for path, _ in module_files}
    source_definitions = tuple(
        item for item in module.definitions if item.module in source_modules
    )
    configured, configured_next = _configured_operators(task, package_root)
    not_actions = _NOT_AN_ACTION.union(configured - configured_next)
    behavior_modules = {module.name}
    behavior_modules.update(
        item.module
        for item in source_definitions
        if item.module is not None
        and item.name in set(INTERFACE_OPERATORS).union(configured)
    )
    relation_names = {"Next"}.union(configured_next)
    relation_actions = {
        action
        for item in source_definitions
        if item.module in behavior_modules and item.name in relation_names
        for action in item.leaf_actions
    }
    behavior_modules.update(
        item.module
        for item in source_definitions
        if item.module is not None and item.name in relation_actions
    )
    interface_definitions = tuple(
        item for item in source_definitions if item.module in behavior_modules
    )
    definitions = {item.name: item for item in interface_definitions}

    notes: list[str] = []
    next_definitions = tuple(
        item
        for item in interface_definitions
        if item.name in relation_names and item.leaf_actions
    )
    # An action is a leaf disjunct that the next-state relation reaches. TLC
    # reports exactly these in a coverage run, so a reachability check can
    # observe them.
    action_names: set[str] = set()
    if not next_definitions:
        notes.append("the root module defines no `Next`, so the record names no action")
    else:
        if any(not item.leaf_actions_complete for item in next_definitions):
            notes.append(
                "SANY did not decompose every disjunct of `Next`, so a curator "
                "must confirm the action list"
            )
        action_names.update(
            name
            for item in next_definitions
            for name in item.leaf_actions
            if name not in not_actions
        )

    # A PlusCal process reads as a wrapper whose body is a disjunction of the
    # labels inside it. The prompt describes the process, so the record names
    # the wrapper as well as the labels it reaches.
    for item in interface_definitions:
        if item.name in not_actions or item.name in action_names:
            continue
        if not _is_declarable(item.name):
            continue
        if item.leaf_actions and set(item.leaf_actions) <= action_names:
            action_names.add(item.name)

    aliases = _public_aliases(package_root)
    # A contract that maps source names to public aliases states the whole
    # public surface of a scored task. A name outside that map is internal,
    # and publishing it would leak a source identifier into a scored prompt.
    # So an aliased package keeps only mapped names and the behavior names.
    anonymised = any(aliases[field] for field in aliases)

    def public(field: str, name: str) -> str | None:
        alias = aliases[field].get(name)
        if alias is not None:
            return alias
        if anonymised and name not in _PUBLIC_BEHAVIOR_NAMES:
            return None
        return name

    actions = [
        _signature(alias, definitions[name].parameters)
        for name, alias in (
            (name, public("actions", name)) for name in sorted(action_names)
        )
        if alias is not None and name in definitions and _is_declarable(name)
    ]
    required_operators = set(INTERFACE_OPERATORS).union(
        configured, aliases["operators"]
    )
    operators = [
        _signature(public("operators", item.name), item.parameters)
        for item in interface_definitions
        if item.name in required_operators
        and item.name not in action_names
        and item.name not in _NOT_AN_OPERATOR
        and _is_declarable(item.name)
        and not item.local
        and public("operators", item.name) is not None
    ]
    # The adapter names the candidate-side behavior API. The source can expose
    # it under a different path or alias, so it is not always in the source
    # definition list above. A candidate must still define these two names.
    operators.extend(_candidate_behavior_operators(package_root))
    missing = [name for name in ("Init", "Next", "Spec") if name not in definitions]
    if missing:
        notes.append("the root module defines no " + ", ".join(f"`{n}`" for n in missing))

    record = {
        "schema_version": "1.0",
        "task_id": task.task_id,
        "interface": {
            "constants": sorted(module.constants),
            "variables": sorted(
                alias
                for alias in (
                    public("variables", name) for name in module.variables
                )
                if alias is not None
            ),
            "actions": sorted(actions),
            "operators": sorted(set(operators)),
        },
    }
    InterfaceRecord.model_validate(record)
    return record, notes
