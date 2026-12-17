"""Read the source position of each name that a rename must edit.

SANY resolves each name to one declaration. A text reader compares spelling,
so it confuses a state variable with a record field, and it misses a variable
that the root module gets through EXTENDS. This module returns the exact
positions instead. The caller checks the text at each position before an edit.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .semantics import (
    DEFAULT_TIMEOUT_SECONDS,
    SHIM_CLASSES,
    SemanticsUnavailable,
    _classpath,
)

SHIM_CLASS_NAME = "SanyPositions"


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


@dataclass(frozen=True)
class ModuleText:
    """The module body, from the end of EXTENDS to the module end."""

    name: str
    extends: tuple[str, ...]
    body: tuple[int, int]
    end: tuple[int, int]
    #: The line, the first column, and the length of each token.
    tokens: tuple[tuple[int, int, int], ...]

@dataclass(frozen=True)
class Positions:
    """What a rename of the root module must edit.

    `modules` holds the root and each module that the root extends. An
    instantiated module is absent, because it keeps its own declarations.
    """

    root: str
    variables: tuple[str, ...]
    modules: dict[str, ModuleText]
    sites: tuple[Site, ...]
    omitted: tuple[OmittedSubstitution, ...]


def read_positions(
    module_path: Path,
    *,
    search_paths: tuple[Path, ...] = (),
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> Positions:
    """Return the positions that SANY resolved.

    This raises an error when SANY reports a parse error or a semantic error.
    """

    if not module_path.is_file():
        raise ValueError(f"module does not exist: {module_path}")
    if not (SHIM_CLASSES / f"{SHIM_CLASS_NAME}.class").is_file():
        raise SemanticsUnavailable(
            "SANY position exporter not built; run ./scripts/build-sany-shim"
        )
    with tempfile.TemporaryDirectory(prefix="tlabench-sany-positions-") as raw:
        work = Path(raw)
        result = subprocess.run(
            [
                "java",
                f"-Djava.io.tmpdir={work}",
                "-cp",
                _classpath(),
                SHIM_CLASS_NAME,
                str(module_path.resolve()),
                *(str(item.resolve()) for item in search_paths),
            ],
            cwd=work,
            env={
                "PATH": os.environ.get("PATH", ""),
                "HOME": str(work),
                "TMPDIR": str(work),
                "LANG": "C.UTF-8",
                "LC_ALL": "C.UTF-8",
            },
            text=True,
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
        )
    if result.returncode != 0:
        raise ValueError(
            f"SANY did not resolve {module_path.name}: {result.stderr.strip()[-2000:]}"
        )
    payload = json.loads(result.stdout)
    return Positions(
        root=payload["root"],
        variables=tuple(payload["variables"]),
        modules={
            item["name"]: ModuleText(
                name=item["name"],
                extends=tuple(item["extends"]),
                body=(item["body_line"], item["body_column"]),
                end=(item["end_line"], item["end_column"]),
                tokens=tuple(
                    (line, column, length) for line, column, length in item["tokens"]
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
    )
