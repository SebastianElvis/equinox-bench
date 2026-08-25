"""Propose a source adapter and a finite configuration for a task package.

A scored task needs a behavior contract and a finite evaluator configuration.
Both are derivable from records the package already carries:

- the source module, its constants, and its variables come from the semantic
  graph that SANY builds,
- the declared source configuration determines the initial and next-state
  operator paths, and
- the finite configuration keeps the CONSTANT block of a declared source
  configuration, so it binds the same values the curator already pinned.

The tool proposes. The reference candidate check accepts or rejects the proposal.
A wrong operator path makes the source-derived positive control fail behavior
comparison, so no proposal enters the scored set without
`tlacurator calibrate-references`.

This tool writes no alias map. Run `tlacurator anonymize-interface`
afterwards, which writes the map and hides the source names.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import yaml

from tla_toolkit.semantics import SemanticsUnavailable, read_module
from tla_toolkit.signatures import strip_comments
from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.tla.behavior import (
    extract_config_model_values,
    extract_constant_config,
    extract_nullary_operator_overrides,
)
from tla_agent_bench.tla.probe import _imported_module_files
from tla_agent_bench.task_package import (
    BEHAVIOR_CONFIG,
    SOURCE_ADAPTER,
    TASK_CONFIGURATIONS,
    TASK_MANIFEST,
)


DEFINITION = re.compile(
    r"^(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*(?:\((?P<parameters>[^)]*)\))?\s*==",
    re.MULTILINE,
)
BOX_ACTION = re.compile(r"\[\]\s*\[(?P<body>.+?)\]_", re.DOTALL)
IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _definitions(text: str) -> dict[str, str]:
    """Return each top-level definition body, keyed by its name."""

    text = strip_comments(text)
    bodies: dict[str, str] = {}
    matches = list(DEFINITION.finditer(text))
    for index, match in enumerate(matches):
        if match.group("parameters"):
            continue
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[start:end]
        body = re.split(r"^={4,}", body, maxsplit=1, flags=re.MULTILINE)[0]
        body = re.split(r"^-{4,}", body, maxsplit=1, flags=re.MULTILINE)[0]
        bodies[match.group("name")] = body.strip()
    return bodies


def _conjuncts(body: str) -> list[str]:
    """Split one definition body into its top-level conjuncts."""

    parts = [
        part.strip()
        for part in re.split(
            r"(?<!/)\s/\\\s|^\s*/\\\s",
            body,
            flags=re.MULTILINE,
        )
    ]
    return [part for part in parts if part]


def _resolve_specification(
    text: str,
    entry: str,
    *,
    depth: int = 0,
) -> tuple[str, str]:
    """Reduce one specification to its initial and next-state operators."""

    if depth > 8:
        raise ValueError(f"{entry} does not reduce within eight steps")
    bodies = _definitions(text)
    if entry not in bodies:
        raise ValueError(f"module does not define {entry}")
    body = bodies[entry]
    box = BOX_ACTION.search(body)
    if box is None:
        names = [
            part
            for part in _conjuncts(body)
            if IDENTIFIER.fullmatch(part) and part in bodies and part != entry
        ]
        if len(names) == 1:
            return _resolve_specification(text, names[0], depth=depth + 1)
        raise ValueError(f"{entry} names no [][...]_vars action")

    action = box.group("body").strip()
    if not IDENTIFIER.fullmatch(action):
        raise ValueError(f"{entry} steps a compound action, not one operator: {action}")
    initial = [
        part
        for part in _conjuncts(body[: box.start()])
        if IDENTIFIER.fullmatch(part) and part in bodies and part != entry
    ]
    if len(initial) != 1:
        names = ", ".join(initial) or "none"
        raise ValueError(
            f"{entry} does not name exactly one initial operator: {names}"
        )
    return initial[0], action


def _operator_pair(module_text: str, config_text: str) -> tuple[str, str]:
    """Return the operator pair that one source configuration declares."""

    config = strip_comments(config_text)
    init = re.search(
        r"^\s*INIT\s+([A-Za-z_][A-Za-z0-9_]*)",
        config,
        re.MULTILINE,
    )
    step = re.search(
        r"^\s*NEXT\s+([A-Za-z_][A-Za-z0-9_]*)",
        config,
        re.MULTILINE,
    )
    if init and step:
        return init.group(1), step.group(1)
    spec = re.search(
        r"^\s*SPECIFICATION\s+([A-Za-z_][A-Za-z0-9_]*)",
        config,
        re.MULTILINE,
    )
    if spec is None:
        raise ValueError("configuration names no INIT/NEXT pair and no SPECIFICATION")
    return _resolve_specification(module_text, spec.group(1))


def propose(package_root: Path) -> dict:
    """Return what the contract and the configuration would hold."""

    package_root = package_root.resolve()
    task, _ = validate_intake_task(
        package_root / TASK_MANIFEST, package_root=package_root
    )
    module_files = _imported_module_files(task, package_root)
    root_name = Path(task.source_record.root).name
    root_path = next((p for p, _ in module_files if p.name == root_name), None)
    if root_path is None:
        raise ValueError(f"root module is missing: {task.source_record.root}")
    semantics = read_module(
        root_path, search_paths=tuple(dict.fromkeys(p.parent for p, _ in module_files))
    )
    module = semantics.root_module()
    if not module.variables:
        raise ValueError("the source module declares no variable")

    source_modules = [root_path] + [
        path
        for path, _ in module_files
        if path != root_path and path.suffix == ".tla"
    ]
    module_text = "\n".join(
        path.read_text(encoding="utf-8", errors="replace")
        for path in source_modules
    )
    if not task.source_record.configs:
        raise ValueError("package declares no configuration")
    first_config = package_root / "upstream" / task.source_record.configs[0]
    if not first_config.is_file():
        raise ValueError("the first declared source configuration is missing")
    init_operator, next_operator = _operator_pair(
        module_text,
        first_config.read_text(encoding="utf-8", errors="replace"),
    )

    # Keep the CONSTANT block of a declared configuration. A curator pinned
    # those values, so this invents no finite bound.
    config_text = ""
    for relative in task.source_record.configs:
        path = package_root / "upstream" / relative
        if not path.is_file():
            continue
        config_text = extract_constant_config(
            path.read_text(encoding="utf-8", errors="replace")
        )
        if config_text:
            break

    contract = {
        "constants": sorted(module.constants),
        "variables": sorted(module.variables),
    }
    if init_operator != "Init":
        contract["source_init_operator_path"] = [init_operator]
    if next_operator != "Next":
        contract["source_next_operator_path"] = [next_operator]
    # Read every nullary definition that the root module resolves, not only
    # the ones it writes itself. A module that EXTENDS another inherits its
    # definitions, and the finite configuration overrides such an inherited
    # definition through the same self-assignment syntax. A reader that skips
    # the inherited definitions records the name as a config-only model value,
    # and the evaluator then leaves the definition in place.
    nullary_definitions = {
        definition.name
        for definition in module.definitions
        if definition.arity == 0
    }
    nullary_operator_overrides = extract_nullary_operator_overrides(
        config_text,
        declared_operators=nullary_definitions,
    )
    if nullary_operator_overrides:
        contract["nullary_operator_overrides"] = nullary_operator_overrides
    config_model_values = extract_config_model_values(
        config_text,
        declared_constants=module.constants,
        declared_operators=nullary_definitions,
    )
    if config_model_values:
        contract["config_model_values"] = config_model_values
    return {"contract": contract, "config": config_text}


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("package", type=Path, nargs="+")
    parser.add_argument("--write", action="store_true")


def run(args: argparse.Namespace) -> int:
    wrote = failed = 0
    for package in args.package:
        try:
            proposal = propose(package)
        except (SemanticsUnavailable, ValueError, OSError, KeyError) as error:
            print(f"{package.name}: REVIEW - {error}", flush=True)
            failed += 1
            continue
        contract = proposal["contract"]
        note = "" if proposal["config"] else "  (no CONSTANT block; empty config)"
        if not args.write:
            print(
                f"{package.name}: {len(contract['variables'])} variables, "
                f"init={contract.get('source_init_operator_path', ['Init'])[0]} "
                f"next={contract.get('source_next_operator_path', ['Next'])[0]}{note}",
                flush=True,
            )
            continue
        task_root = package.resolve()
        adapter = task_root / SOURCE_ADAPTER
        adapter.parent.mkdir(parents=True, exist_ok=True)
        stored = dict(contract)
        stored.pop("constants")
        stored.pop("variables")
        adapter.write_text(
            yaml.safe_dump(stored, sort_keys=False), encoding="utf-8"
        )
        config_text = (
            (proposal["config"] + "\n") if proposal["config"] else ""
        )
        (task_root / BEHAVIOR_CONFIG).write_text(config_text, encoding="utf-8")
        # The agent codes against the same finite configuration that the
        # evaluator checks, so the public configuration is the derived one.
        # It carries no new bound: both come from the pinned source's own
        # CONSTANT block. Keep a configuration a curator already wrote.
        public_config = task_root / TASK_CONFIGURATIONS / "small.cfg"
        if not public_config.is_file():
            public_config.parent.mkdir(parents=True, exist_ok=True)
            public_config.write_text(config_text, encoding="utf-8")
        wrote += 1
        print(f"{package.name}: wrote contract and configuration{note}", flush=True)

    print(f"\nwrote {wrote} | review {failed}")
    return 0 if failed == 0 else 1
