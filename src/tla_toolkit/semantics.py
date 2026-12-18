"""Read one TLA+ module through SANY, the reference front end.

SANY resolves EXTENDS, INSTANCE substitution, operator arity, and definition
scope. A reader that recovers those facts from module text with regular
expressions gets them wrong on ordinary TLA+: a comment between two conjuncts,
an unnamed INSTANCE that re-homes every definition, or one variable that two
modules in one closure declare.

This module states the rule once, the way `interface.py` states the interface
resolution rule once. Every reader that needs a declaration, an arity, or the
instantiation graph reads it from here, so no two readers can disagree.

The exporter needs a build step. Run `./scripts/build-sany-shim` after
`./scripts/fetch-tools`.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
# The exporter belongs to one exact JAR, so an installed copy keeps it beside
# that JAR instead of inside the package. `TLA_SANY_SHIM` names that directory,
# which lets the evaluator image carry the classes it built at image build
# time. A checkout keeps using the path that `scripts/build-sany-shim` writes.
SHIM_CLASSES = Path(
    os.environ.get("TLA_SANY_SHIM") or ROOT / "tools" / "sany-shim"
)
SHIM_CLASS_NAME = "SanySemantics"
DEFAULT_TIMEOUT_SECONDS = 120


class SemanticsUnavailable(RuntimeError):
    """The exporter is absent, so no reader may fall back to guessing."""


@dataclass(frozen=True)
class Definition:
    """One operator definition that SANY resolved."""

    name: str
    arity: int
    #: The formal parameter names that the source wrote, in order. An
    #: interface renders a signature from these, so it reads like the source.
    parameters: tuple[str, ...]
    local: bool
    module: str | None
    line: int
    body: str | None = None
    #: The SANY level: 0 constant, 1 state, 2 action, 3 temporal.
    level: int | None = None
    #: The named actions that this definition's next-state relation reduces to.
    #: TLC expands a definition whose body is a disjunction, so a wrapper such
    #: as `Philosopher == Loop \\/ Think \\/ Eat` does not appear here and its
    #: three disjuncts do.
    leaf_actions: tuple[str, ...] = ()
    #: False when part of the relation is an unnamed inline action, which no
    #: interface can declare and no coverage report can count.
    leaf_actions_complete: bool = True


@dataclass(frozen=True)
class Module:
    """One module that SANY resolved, with the names it declares."""

    name: str
    constants: tuple[str, ...] = ()
    variables: tuple[str, ...] = ()
    definitions: tuple[Definition, ...] = ()
    instances: tuple[str, ...] = ()
    instance_names: tuple[str, ...] = ()
    statements: tuple[str, ...] = ()
    extends: tuple[str, ...] = ()

    def own_definitions(self) -> tuple[Definition, ...]:
        """Return the definitions that this module itself introduces.

        SANY re-homes a definition that an unnamed INSTANCE supplies, so this
        filter reports what the module contributes rather than what it inherits.
        """

        return tuple(item for item in self.definitions if item.module == self.name)


@dataclass(frozen=True)
class Semantics:
    """The resolved module set of one root module."""

    root: str
    modules: dict[str, Module] = field(default_factory=dict)

    def root_module(self) -> Module:
        return self.modules[self.root]

    def declares(self, variable: str) -> tuple[str, ...]:
        """Return every module that declares one state variable, in order."""

        return tuple(
            name
            for name, module in sorted(self.modules.items())
            if variable in module.variables
        )


def _jar() -> Path:
    configured = os.environ.get("TLAPLUS_JAR")
    jar = Path(configured) if configured else ROOT / "tools" / "tla2tools.jar"
    if not jar.is_file():
        raise SemanticsUnavailable(
            "TLA+ Tools JAR not found; set TLAPLUS_JAR or run scripts/fetch-tools"
        )
    return jar


def _classpath(exporter: str) -> str:
    if not (SHIM_CLASSES / f"{exporter}.class").is_file():
        raise SemanticsUnavailable(
            "SANY exporter not built; run ./scripts/build-sany-shim"
        )
    return os.pathsep.join([str(_jar()), str(SHIM_CLASSES)])


def run_exporter(
    exporter: str,
    module_path: Path,
    *,
    search_paths: tuple[Path, ...] = (),
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Run one SANY exporter on one module and return its JSON output."""

    if not module_path.is_file():
        raise ValueError(f"module does not exist: {module_path}")
    with tempfile.TemporaryDirectory(prefix="tlabench-sany-semantics-") as raw:
        work = Path(raw)
        command = [
            "java",
            f"-Djava.io.tmpdir={work}",
            "-cp",
            _classpath(exporter),
            exporter,
            str(module_path.resolve()),
            *(str(item.resolve()) for item in search_paths),
        ]
        env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(work),
            "TMPDIR": str(work),
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
        }
        try:
            result = subprocess.run(
                command,
                cwd=work,
                env=env,
                text=True,
                capture_output=True,
                timeout=timeout_seconds,
                check=False,
            )
        except FileNotFoundError as exc:
            raise SemanticsUnavailable("java not found; install a JDK") from exc
    if result.returncode < 0:
        raise SemanticsUnavailable(f"signal {-result.returncode} stopped {exporter}")
    if result.returncode != 0:
        raise ValueError(
            f"SANY did not resolve {module_path.name}: {result.stderr.strip()[-2000:]}"
        )
    return json.loads(result.stdout)


def read_module(
    module_path: Path,
    *,
    search_paths: tuple[Path, ...] = (),
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> Semantics:
    """Return what SANY resolved for one module and its closure.

    This raises rather than returning a partial reading. A caller that cannot
    read a module must report that, because a guess becomes a wrong record.
    """

    payload = run_exporter(
        SHIM_CLASS_NAME,
        module_path,
        search_paths=search_paths,
        timeout_seconds=timeout_seconds,
    )
    modules: dict[str, Module] = {}
    for raw in payload["modules"]:
        definitions = tuple(
            Definition(
                name=item["name"],
                arity=int(item["arity"]),
                parameters=tuple(item.get("parameters", ())),
                local=bool(item["local"]),
                module=item.get("module"),
                line=int(item.get("line", -1)),
                body=item.get("body"),
                level=item.get("level"),
                leaf_actions=tuple(item.get("leaf_actions", ())),
                leaf_actions_complete=bool(
                    item.get("leaf_actions_complete", True)
                ),
            )
            for item in raw["definitions"]
        )
        modules[raw["name"]] = Module(
            name=raw["name"],
            constants=tuple(raw["constants"]),
            variables=tuple(raw["variables"]),
            definitions=definitions,
            instances=tuple(
                item["module"] for item in raw["instances"] if item.get("module")
            ),
            instance_names=tuple(
                item["name"] for item in raw["instances"] if item.get("name")
            ),
            statements=tuple(raw.get("statements", ())),
            extends=tuple(raw["extends"]),
        )
    return Semantics(root=payload["root"], modules=modules)
