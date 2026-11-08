"""Report observable values that a scored prompt does not state.

The evaluator compares the observable variables by value. A prompt must
therefore state every alias role, every string literal, and every record field
that the reference can place in an observable variable. This check runs the
reference at its finite behavior configuration and reads every reachable
observable value. It reports each alias that the prompt body never names, each
literal that the prompt body never states, and each record field that the
prompt body never names.

A literal that the reference defines as an alias-named constant does not need
a spelling in the prompt. The scorer binds such an alias to the source value,
so the report lists it as bound rather than as missing.

The check writes one JSON report. It changes no task package and derives no
benchmark score.
"""

from __future__ import annotations

import argparse
import json
import re
import tempfile
from pathlib import Path

from tla_agent_bench.evaluator.scoring import behavior_reference
from tla_agent_bench.interface import declared_interface
from tla_agent_bench.io import directory_digest, load_model
from tla_agent_bench.models import TaskSpec
from tla_agent_bench.task_package import TASK_MANIFEST
from tla_agent_bench.tla.behavior import (
    _STRING_LITERAL,
    evaluate_task_behavior,
    load_behavior_contract,
    render_source_candidate,
    source_closure_module_texts,
)
from tla_agent_bench.tla.probe import pinned_toolchain
from tla_toolkit.signatures import strip_comments
from tla_toolkit.trace_basis import RawGraph

from .validate_public_inputs import evaluation_task_ids

ROOT = Path(__file__).resolve().parents[2]
PROMPT = Path("task-input/prompt.md")
_RECORD_FIELD = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\|->")
_INTERFACE_HEADING = re.compile(r"^## Observable Interface\b", re.MULTILINE)


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "task",
        type=Path,
        nargs="*",
        help="task package roots; the default is the scored task set",
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--timeout-seconds",
        type=int,
        default=120,
    )


def prompt_body(task_root: Path) -> str:
    """Return the prompt text that describes the protocol.

    The Observable Interface section only lists the aliases, so a name that
    appears only there has no stated role.
    """

    text = (task_root / PROMPT).read_text(encoding="utf-8")
    return _INTERFACE_HEADING.split(text, maxsplit=1)[0]


def _mentions(body: str, word: str) -> bool:
    return re.search(rf"(?<![A-Za-z0-9_]){re.escape(word)}(?![A-Za-z0-9_])", body) is not None


def bound_literals(task_root: Path, task: TaskSpec, contract) -> dict[str, str]:
    """Return each source literal that an alias-named constant defines."""

    texts = source_closure_module_texts(task, task_root)
    bound: dict[str, str] = {}
    for source_name, alias in contract.source_operators.items():
        pattern = re.compile(
            rf"^[ \t]*{re.escape(source_name)}[ \t]*==[ \t]*"
            rf"({_STRING_LITERAL.pattern})[ \t]*(?:\\\*.*)?$",
            re.MULTILINE,
        )
        values = [m.group(1) for text in texts for m in pattern.finditer(text)]
        if len(values) == 1:
            bound[values[0]] = alias
    return bound


def observable_values(graph: RawGraph, observable: dict[str, str]) -> dict[str, set[str]]:
    """Return every reachable value of each observable alias."""

    values: dict[str, set[str]] = {alias: set() for alias in observable.values()}
    for state in graph.states.values():
        for name, alias in observable.items():
            # The graph wrapper names a state variable by its public alias.
            value = state.get(alias, state.get(name))
            if value is not None:
                values[alias].add(value)
    return values


def report_task(task_root: Path, toolchain, timeout_seconds: int) -> dict:
    task = load_model(task_root / TASK_MANIFEST, TaskSpec)
    contract_path, config_path = behavior_reference(task_root)
    contract = load_behavior_contract(task_root, contract_path)
    interface = declared_interface(task_root)
    body = prompt_body(task_root)
    observable = contract.source_variables or {
        name: name for name in contract.variables
    }
    graphs: dict[str, RawGraph | None] = {}
    with tempfile.TemporaryDirectory(prefix="tlacurator-encoding-") as raw:
        candidate = Path(raw)
        (candidate / "Solution.tla").write_text(
            render_source_candidate(contract), encoding="utf-8"
        )
        evaluate_task_behavior(
            task_root / TASK_MANIFEST,
            candidate,
            contract_path,
            config_path,
            toolchain,
            timeout_seconds=timeout_seconds,
            graph_sink=graphs.__setitem__,
        )
    graph = graphs.get("source")
    record: dict = {
        "task": task_root.name,
        "task_digest": directory_digest(task_root),
        "unnamed_aliases": sorted(
            alias for alias in interface.variables if not _mentions(body, alias)
        )
        if interface is not None
        else [],
    }
    bound = bound_literals(task_root, task, contract)
    literals: dict[str, set[str]] = {}
    fields: dict[str, set[str]] = {}
    if graph is None:
        # The finite graph exceeded its budget. The source text then gives an
        # upper bound: it lists every literal and field that any value can
        # hold, including values of hidden variables.
        for text in source_closure_module_texts(task, task_root):
            code = strip_comments(text)
            for literal in _STRING_LITERAL.findall(code):
                literals.setdefault(literal, set()).add("source text")
            for field in _RECORD_FIELD.findall(code):
                fields.setdefault(field, set()).add("source text")
    else:
        for alias, values in observable_values(graph, observable).items():
            for value in values:
                for literal in _STRING_LITERAL.findall(value):
                    literals.setdefault(literal, set()).add(alias)
                for field in _RECORD_FIELD.findall(value):
                    fields.setdefault(field, set()).add(alias)
    record.update(
        {
            "graph": "complete" if graph is not None else "source_text",
            "reachable_states": len(graph.states) if graph is not None else None,
            "bound_literals": sorted(
                literal
                for literal in literals
                if literal in bound and _mentions(body, bound[literal])
            ),
            "unstated_literals": {
                literal: sorted(aliases)
                for literal, aliases in sorted(literals.items())
                if not _mentions(body, literal[1:-1])
                and not (literal in bound and _mentions(body, bound[literal]))
            },
            "unstated_fields": {
                field: sorted(aliases)
                for field, aliases in sorted(fields.items())
                if not _mentions(body, field)
            },
        }
    )
    return record


def run(args: argparse.Namespace) -> int:
    roots = (
        [path.resolve() for path in args.task]
        if args.task
        else [ROOT / "dataset/tasks" / name for name in sorted(evaluation_task_ids())]
    )
    toolchain = pinned_toolchain()
    records = []
    for task_root in roots:
        try:
            record = report_task(task_root, toolchain, args.timeout_seconds)
        except (OSError, RuntimeError, ValueError) as exc:
            record = {
                "task": task_root.name,
                "graph": "error",
                "error": f"{type(exc).__name__}: {exc}",
            }
        records.append(record)
        gaps = (
            len(record.get("unnamed_aliases", []))
            + len(record.get("unstated_literals", {}))
            + len(record.get("unstated_fields", {}))
        )
        print(f"{task_root.name}: {record['graph']} gaps={gaps}", flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "kind": "observable_encoding_report",
                "records": records,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    incomplete = [record for record in records if record["graph"] == "error"]
    return 1 if incomplete else 0
