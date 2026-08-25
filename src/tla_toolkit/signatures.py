from __future__ import annotations

import re
from typing import Any


MODULE_HEADER = re.compile(
    r"^\s*-{4,}\s*MODULE\s+([A-Za-z][A-Za-z0-9_]*)\s*-{4,}\s*$"
)
MODULE_END = re.compile(r"^\s*={4,}\s*$")
DECLARATION = re.compile(r"^\s*(CONSTANTS?|VARIABLES?)\b(.*)$")
DECLARATION_ITEM = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_]*)(?:\s*\(([^()]*)\))?$"
)
DEFINITION = re.compile(
    r"^(?:ASSUMPTION[ \t]+)?([A-Za-z][A-Za-z0-9_]*)"
    r"[ \t]*(?:\((.*?)\))?[ \t]*=="
)
# A TLA+ name holds letters, digits, and underscores, and it carries at least
# one letter. A PlusCal translation writes the whole grammar: `1aMessage` in
# the pinned Byzantine Paxos source, `_acked` in the pinned KRaft source. A
# narrower grammar rejects a name that the pinned source defines.
SIGNATURE = re.compile(r"^([A-Za-z0-9_]*[A-Za-z][A-Za-z0-9_]*)(?:\((.*)\))?$")


def strip_comments_and_strings(text: str) -> str:
    """Blank TLA+ comments and strings while preserving lines and columns."""

    return _blank(text, keep_strings=False)


def strip_comments(text: str) -> str:
    """Blank TLA+ comments and keep string literals, lines, and columns.

    A TLC configuration carries string values, such as ``None = "none"``, so a
    reader that blanks a string loses the value it needs. A string can also
    contain ``(*``, ``*)``, or ``\\*``, and a reader that does not track string
    state treats those characters as a comment and truncates the file.

    Use this for a configuration or for any text whose string values matter.
    Use `strip_comments_and_strings` when only the code structure matters.
    """

    return _blank(text, keep_strings=True)


def _blank(text: str, *, keep_strings: bool) -> str:
    """Blank TLA+ comments, and optionally strings, keeping every position.

    Block comments nest in TLA+, so the scanner counts depth rather than
    searching for the first ``*)``. A comment delimiter inside a string is not
    a comment, so the scanner tracks string state and honours the ``\\``
    escape.
    """

    output: list[str] = []
    index = 0
    block_depth = 0
    in_string = False
    while index < len(text):
        pair = text[index : index + 2]
        char = text[index]
        if in_string and keep_strings:
            # Copy the literal through, so a delimiter inside it stays inert.
            if char == "\\" and index + 1 < len(text):
                output.append(text[index : index + 2])
                index += 2
                continue
            output.append(char)
            if char == '"':
                in_string = False
            index += 1
            continue
        if keep_strings and not block_depth and char == '"':
            in_string = True
            output.append(char)
            index += 1
            continue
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


def split_items(text: str) -> list[str]:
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


def parse_signature_parameters(value: str) -> tuple[str, list[str]]:
    """Split one API signature into its name and its declared parameters."""

    match = SIGNATURE.fullmatch(value.strip())
    if match is None:
        raise ValueError(f"invalid API signature: {value!r}")
    parameters = [] if match.group(2) is None else split_items(match.group(2))
    if any(not parameter for parameter in parameters):
        raise ValueError(f"empty API parameter: {value!r}")
    return match.group(1), parameters


def parse_signature(value: str) -> tuple[str, int]:
    name, parameters = parse_signature_parameters(value)
    return name, len(parameters)


def parse_module_interface(source: bytes) -> dict[str, Any]:
    """Read direct outer-module constants, variables, and operator arities.

    This is a conservative diagnostic parser. SANY remains authoritative for
    TLA+ syntax. Unsupported or ambiguous declarations make the API check
    unavailable instead of guessing.
    """

    stripped = strip_comments_and_strings(source.decode("utf-8"))
    lines = stripped.splitlines()
    module_name: str | None = None
    depth = 0
    constants: list[str] = []
    variables: list[str] = []
    operators: list[tuple[str, int]] = []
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
        if declaration is not None:
            kind = declaration.group(1)
            chunks = [declaration.group(2)]
            while True:
                joined = " ".join(chunk.strip() for chunk in chunks).strip()
                if joined and not joined.rstrip().endswith(","):
                    try:
                        split_items(joined)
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
            try:
                raw_items = split_items(
                    " ".join(chunk.strip() for chunk in chunks).strip()
                )
            except ValueError:
                issues.append("unsupported_declaration_syntax")
                raw_items = []
            target = constants if kind.startswith("CONSTANT") else variables
            for raw in raw_items:
                match = DECLARATION_ITEM.fullmatch(raw)
                if match is None or (
                    kind.startswith("VARIABLE") and match.group(2) is not None
                ):
                    issues.append("unsupported_declaration_syntax")
                    continue
                target.append(match.group(1))
            index += 1
            continue

        definition = DEFINITION.match(line)
        if definition is not None:
            try:
                parameters = (
                    []
                    if definition.group(2) is None
                    else split_items(definition.group(2))
                )
            except ValueError:
                issues.append("unsupported_operator_signature")
            else:
                operators.append((definition.group(1), len(parameters)))
        index += 1

    if module_name is None:
        issues.append("outer_module_header_not_found")
    if module_name is not None and not saw_outer_end:
        issues.append("outer_module_terminator_not_found")
    if len(constants) != len(set(constants)) or len(variables) != len(set(variables)):
        issues.append("duplicate_declaration")
    if set(constants).intersection(variables):
        issues.append("constant_variable_name_overlap")
    if len(operators) != len(set(operators)):
        issues.append("duplicate_operator_signature")
    return {
        "supported": not issues,
        "issues": sorted(set(issues)),
        "module_name": module_name,
        "constants": sorted(set(constants)),
        "variables": sorted(set(variables)),
        "operators": sorted(set(operators)),
    }
