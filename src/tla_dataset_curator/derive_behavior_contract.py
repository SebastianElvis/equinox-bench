"""Propose a source adapter and a finite configuration for a task package.

A scored task needs a behavior contract and a finite evaluator configuration.
Both are derivable from records the package already carries:

- the source module, its constants, and its variables come from the semantic
  graph that SANY builds,
- the initial and next-state operator paths come from
  `tlacurator derive-behavior-operators`, and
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
import json
from pathlib import Path

import yaml

from tla_toolkit.semantics import SemanticsUnavailable, read_module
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

WRAPPER_MODULE = "Solution"


def propose(package_root: Path, operators: dict[str, dict]) -> dict:
    """Return what the contract and the configuration would hold."""

    package_root = package_root.resolve()
    record = operators.get(package_root.name)
    if record is None or "error" in record:
        raise ValueError("no resolved initial and next-state operator pair")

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
        "schema_version": "1.0",
        "source_module": root_path.stem,
        "wrapper_module": WRAPPER_MODULE,
        "constants": sorted(module.constants),
        "variables": sorted(module.variables),
        "init_operator": "Init",
        "next_operator": "Next",
        "allow_stuttering": True,
        "source_init_operator_path": [record["init"]],
        "source_next_operator_path": [record["next"]],
    }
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
    parser.add_argument(
        "--operators",
        type=Path,
        required=True,
        help="the JSON record that `tlacurator derive-behavior-operators` writes",
    )
    parser.add_argument("--write", action="store_true")


def run(args: argparse.Namespace) -> int:

    raw = json.loads(args.operators.read_text(encoding="utf-8"))
    operators = {item["task"]: item for item in raw}

    wrote = failed = 0
    for package in args.package:
        try:
            proposal = propose(package, operators)
        except (SemanticsUnavailable, ValueError, OSError, KeyError) as error:
            print(f"{package.name}: REVIEW - {error}", flush=True)
            failed += 1
            continue
        contract = proposal["contract"]
        note = "" if proposal["config"] else "  (no CONSTANT block; empty config)"
        if not args.write:
            print(
                f"{package.name}: {len(contract['variables'])} variables, "
                f"init={contract['source_init_operator_path'][0]} "
                f"next={contract['source_next_operator_path'][0]}{note}",
                flush=True,
            )
            continue
        task_root = package.resolve()
        adapter = task_root / SOURCE_ADAPTER
        adapter.parent.mkdir(parents=True, exist_ok=True)
        adapter.write_text(
            yaml.safe_dump(contract, sort_keys=False), encoding="utf-8"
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
