from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..io import load_model
from ..models import TaskSpec
from ..task_package import TASK_MANIFEST
from .validation import ValidationFailure


_IDENTIFIER_RE = re.compile(r"\b[A-Za-z][A-Za-z0-9_]*\b")
_STRING_RE = re.compile(r'"(?:[^"\\]|\\.)*"')
_QUALIFIED_OPERATOR_RE = re.compile(
    r"\b[A-Za-z][A-Za-z0-9_]*![A-Za-z][A-Za-z0-9_]*\b"
)
_BACKSLASH_OPERATOR_RE = re.compile(r"\\[A-Za-z]+")
_BOUND_RE = re.compile(r"\b([A-Za-z][A-Za-z0-9_]*)\s*\\in\b")
_FIELD_RE = re.compile(r"\b([A-Za-z][A-Za-z0-9_]*)\s*(?::|\|->)")
_BUILTINS = {
    "BOOLEAN",
    "Cardinality",
    "Int",
    "Nat",
    "Seq",
    "STRING",
    "SUBSET",
}
_INFORMAL_MARKERS = (
    " cross ",
    " minus ",
    " union ",
    "set of ",
    "duplicate-free",
    "fixed ",
)


def _balanced(expression: str) -> bool:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[str] = []
    for character in _STRING_RE.sub('""', expression):
        if character in "([{":
            stack.append(character)
        elif character in pairs:
            if not stack or stack.pop() != pairs[character]:
                return False
    return not stack


def _unknown_identifiers(
    expression: str,
    *,
    constants: set[str],
    aliases: set[str],
    public_operators: set[str],
) -> list[str]:
    without_strings = _STRING_RE.sub("", expression)
    without_qualified = _QUALIFIED_OPERATOR_RE.sub("", without_strings)
    locally_defined = set(_BOUND_RE.findall(without_qualified))
    field_names = set(_FIELD_RE.findall(without_qualified))
    without_operators = _BACKSLASH_OPERATOR_RE.sub("", without_qualified)
    permitted = (
        constants
        | aliases
        | public_operators
        | locally_defined
        | field_names
        | _BUILTINS
    )
    return sorted(set(_IDENTIFIER_RE.findall(without_operators)) - permitted)


def _alias_cycles(definitions: dict[str, str]) -> list[list[str]]:
    aliases = set(definitions)
    dependencies = {
        name: set(_IDENTIFIER_RE.findall(_STRING_RE.sub("", expression))) & aliases
        for name, expression in definitions.items()
    }
    cycles: list[list[str]] = []
    visiting: list[str] = []
    visited: set[str] = set()

    def visit(name: str) -> None:
        if name in visiting:
            start = visiting.index(name)
            cycle = visiting[start:] + [name]
            if cycle not in cycles:
                cycles.append(cycle)
            return
        if name in visited:
            return
        visiting.append(name)
        for dependency in sorted(dependencies[name]):
            visit(dependency)
        visiting.pop()
        visited.add(name)

    for alias in sorted(aliases):
        visit(alias)
    return cycles


def lint_observable_contract(task: TaskSpec) -> dict[str, Any]:
    """Check that observable types are self-contained, executable TLA+ expressions.

    Constants are public atoms supplied by the task. Any other named type must be
    declared in ``observable.type_definitions``. Quoted strings, record fields,
    set-comprehension binders, and module-qualified constructors are recognized
    directly.

    The lint reads the TLA+ types in the manifest ``observable`` block. A
    committed ``interface.yaml`` names the public identifiers but declares no
    type, so it cannot supply this input. A task package that holds no
    ``observable`` block has nothing to check, which stays an error.
    """

    if task.observable is None:
        raise ValidationFailure(
            "contract lint requires a curated observable interface in the manifest"
        )
    constants = set(task.constants)
    definitions = task.observable.type_definitions
    aliases = set(definitions)
    public_operators = set(task.observable.required_operators)
    issues: list[dict[str, str]] = []

    collisions = sorted((constants | _BUILTINS) & aliases)
    for name in collisions:
        issues.append(
            {
                "location": f"observable.type_definitions.{name}",
                "code": "shadowed-type-alias",
                "message": f"type alias {name!r} shadows a task constant or built-in",
            }
        )

    expressions = [
        (f"observable.type_definitions.{name}", expression)
        for name, expression in sorted(definitions.items())
    ]
    expressions.extend(
        (f"observable.variables.{variable.name}.tla_type", variable.tla_type)
        for variable in task.observable.variables
    )
    for location, expression in expressions:
        normalized = f" {expression.lower()} "
        markers = [marker.strip() for marker in _INFORMAL_MARKERS if marker in normalized]
        if markers:
            issues.append(
                {
                    "location": location,
                    "code": "informal-type-syntax",
                    "message": "replace informal syntax with TLA+: " + ", ".join(markers),
                }
            )
        if not _balanced(expression):
            issues.append(
                {
                    "location": location,
                    "code": "unbalanced-type-expression",
                    "message": "type expression has unbalanced (), [], or {} delimiters",
                }
            )
        unknown = _unknown_identifiers(
            expression,
            constants=constants,
            aliases=aliases,
            public_operators=public_operators,
        )
        if unknown:
            issues.append(
                {
                    "location": location,
                    "code": "undefined-type-name",
                    "message": "undefined public type names or atoms: " + ", ".join(unknown),
                }
            )

    for cycle in _alias_cycles(definitions):
        issues.append(
            {
                "location": "observable.type_definitions",
                "code": "cyclic-type-alias",
                "message": "cyclic type aliases: " + " -> ".join(cycle),
            }
        )

    return {
        "valid": not issues,
        "task_id": task.task_id,
        "variables_checked": len(task.observable.variables),
        "type_definitions_checked": len(definitions),
        "issues": issues,
    }


def lint_task_contract(task_root: Path) -> dict[str, Any]:
    return lint_observable_contract(load_model(task_root / TASK_MANIFEST, TaskSpec))
