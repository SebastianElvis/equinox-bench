"""Read the source position of each name that a rename must edit.

SANY resolves each name to one declaration. A text reader compares spelling,
so it confuses a state variable with a record field, and it misses a variable
that the root module gets through EXTENDS. This module returns the exact
positions instead. The caller checks the text at each position before an edit.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .semantics import run_exporter


@dataclass(frozen=True, order=True)
class Site:
    """One token that names a variable or a definition of the root module."""

    module: str
    line: int
    column: int
    name: str


@dataclass(frozen=True, order=True)
class OmittedSubstitution:
    """One INSTANCE substitution that the source leaves implicit."""

    module: str
    line: int
    #: The first column of the token that the new text must follow. It is WITH,
    #: or the module name when the statement has no WITH clause.
    column: int
    #: True when the statement already has a WITH clause.
    has_with: bool
    name: str
    value: str


@dataclass(frozen=True, order=True)
class IdentityInstance:
    """One unnamed INSTANCE that maps each declaration to its own name.

    The body of the target, without its declarations, has the same meaning.
    """

    module: str
    line: int
    column: int
    end_line: int
    end_column: int
    target: str


@dataclass(frozen=True)
class ModuleText:
    """The module body, from the end of EXTENDS to the module end."""

    name: str
    extends: tuple[str, ...]
    body: tuple[int, int]
    end: tuple[int, int]
    #: The range of each CONSTANT and VARIABLE statement: the first line and
    #: column, then the last line and column.
    declarations: tuple[tuple[int, int, int, int], ...]
    #: The line, the first column, and the length of each token.
    tokens: tuple[tuple[int, int, int], ...]
    #: The range and the tokens of each operator definition, in source order.
    operators: tuple[tuple[tuple[int, int, int, int], tuple[str, ...]], ...]


@dataclass(frozen=True)
class Positions:
    """What a rename of the root module must edit.

    `modules` holds the root and each module that the root extends. An
    instantiated module is absent, because it keeps its own declarations.
    """

    root: str
    variables: tuple[str, ...]
    #: Each name that SANY found twice. SANY uses one of the two and warns.
    repeated: frozenset[str]
    modules: dict[str, ModuleText]
    sites: tuple[Site, ...]
    omitted: tuple[OmittedSubstitution, ...]
    identity_instances: tuple[IdentityInstance, ...]


def read_positions(module_path: Path) -> Positions:
    """Return the positions that SANY resolved.

    Every other module of the closure must be in the same directory. This
    raises an error when SANY reports a parse error or a semantic error.
    """

    payload = run_exporter("SanyPositions", module_path)
    return Positions(
        root=payload["root"],
        variables=tuple(payload["variables"]),
        repeated=frozenset(payload["repeated"]),
        modules={
            item["name"]: ModuleText(
                name=item["name"],
                extends=tuple(item["extends"]),
                body=(item["body_line"], item["body_column"]),
                end=(item["end_line"], item["end_column"]),
                declarations=tuple(
                    (first, start, last, end)
                    for first, start, last, end in item["declarations"]
                ),
                tokens=tuple(
                    (line, column, length) for line, column, length in item["tokens"]
                ),
                operators=tuple(
                    (tuple(operator["range"]), tuple(operator["tokens"]))
                    for operator in item["operators"]
                ),
            )
            for item in payload["modules"]
        },
        sites=tuple(
            sorted(
                {
                    Site(item["module"], item["line"], item["column"], item["name"])
                    for item in payload["sites"]
                }
            )
        ),
        omitted=tuple(
            sorted(
                {
                    OmittedSubstitution(
                        item["module"],
                        item["line"],
                        item["column"],
                        item["with"],
                        item["name"],
                        item["value"],
                    )
                    for item in payload["omitted"]
                }
            )
        ),
        identity_instances=tuple(
            sorted(
                {
                    IdentityInstance(
                        item["module"],
                        item["line"],
                        item["column"],
                        item["end_line"],
                        item["end_column"],
                        item["target"],
                    )
                    for item in payload["identity_instances"]
                }
            )
        ),
    )
