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
import hashlib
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
    """Return the public text that states observable values.

    The Observable Interface section only lists the aliases, so a name that
    appears only there has no stated role. The public finite configurations
    give the agent every model value and constant, so their text counts as
    stated.
    """

    text = (task_root / PROMPT).read_text(encoding="utf-8")
    configurations = sorted((task_root / "task-input/configurations").glob("*.cfg"))
    return "\n".join(
        [
            _INTERFACE_HEADING.split(text, maxsplit=1)[0],
            *(path.read_text(encoding="utf-8") for path in configurations),
        ]
    )


def _stated_literal(body: str, literal: str) -> bool:
    """Return whether the public text states one string value.

    TLC prints a typed model value such as ``p1`` as ``p1_OF_PROC``, so the
    model value name itself counts.
    """

    value = literal[1:-1]
    # A typed model value comes from the evaluator's own finite configuration,
    # which binds it in both modules, so no prompt needs to state it.
    if re.fullmatch(r"[A-Za-z0-9_]+_OF_[A-Z][A-Z0-9_]*", value):
        return True
    return _mentions(body, value)


def _mentions(body: str, word: str) -> bool:
    return re.search(rf"(?<![A-Za-z0-9_]){re.escape(word)}(?![A-Za-z0-9_])", body) is not None


def source_texts(task_root: Path, task: TaskSpec) -> list[str]:
    """Return the pinned root module and every module that it reaches."""

    root = task_root / "upstream" / task.source_record.root
    return [
        root.read_text(encoding="utf-8"),
        *source_closure_module_texts(task, task_root),
    ]


def bound_literals(task_root: Path, task: TaskSpec, contract) -> dict[str, str]:
    """Return each source literal that an alias-named constant defines."""

    texts = source_texts(task_root, task)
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


_DUMP_ASSIGNMENT = re.compile(r"^/\\ ([A-Za-z][A-Za-z0-9_]*) = ")


def scan_state_dump(
    path: Path, observable: dict[str, str]
) -> tuple[int, dict[str, set[str]], dict[str, set[str]]]:
    """Stream one plain TLC state dump and collect observable tokens.

    The dump can hold millions of states, so the reader keeps only the string
    literals and record fields of each observable alias. A value can span
    several lines; a line belongs to the last assignment above it.
    """

    aliases = {name: alias for name, alias in observable.items()}
    aliases.update({alias: alias for alias in observable.values()})
    literals: dict[str, set[str]] = {}
    fields: dict[str, set[str]] = {}
    states = 0
    current: str | None = None
    with path.open(encoding="utf-8") as dump:
        for line in dump:
            if line.startswith("State "):
                states += 1
                current = None
                continue
            match = _DUMP_ASSIGNMENT.match(line)
            if match is not None:
                current = aliases.get(match.group(1))
                line = line[match.end():]
            if current is None:
                continue
            for literal in _STRING_LITERAL.findall(line):
                literals.setdefault(literal, set()).add(current)
            for field in _RECORD_FIELD.findall(line):
                fields.setdefault(field, set()).add(current)
    return states, literals, fields


def scan_source_text(
    texts: list[str],
) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Collect every string literal and record field in the source text."""

    literals: dict[str, set[str]] = {}
    fields: dict[str, set[str]] = {}
    for text in texts:
        code = strip_comments(text)
        for literal in _STRING_LITERAL.findall(code):
            # A message with spaces is an assertion or print text, not a
            # state value.
            if not re.search(r"\s", literal):
                literals.setdefault(literal, set()).add("source text")
        for match in _RECORD_FIELD.finditer(code):
            # `[x \in DOMAIN s |-> e]` builds a function; s is no field.
            if re.search(r"\[[^\[\]|]*\\in[^\[\]|]*$", code[: match.start()]):
                continue
            fields.setdefault(match.group(1), set()).add("source text")
    return literals, fields


def report_task(task_root: Path, toolchain, timeout_seconds: int) -> dict:
    task = load_model(task_root / TASK_MANIFEST, TaskSpec)
    contract_path, config_path = behavior_reference(task_root)
    contract = load_behavior_contract(task_root, contract_path)
    interface = declared_interface(task_root)
    body = prompt_body(task_root)
    observable = contract.source_variables or {
        name: name for name in contract.variables
    }
    scans: dict[str, tuple[int, dict[str, set[str]], dict[str, set[str]]]] = {}

    def sink(name: str, dump: Path | None) -> None:
        if dump is not None:
            scans[name] = scan_state_dump(dump, observable)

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
            graph_sink=sink,
        )
    scan = scans.get("source")
    record: dict = {
        "task": task_root.name,
        "task_digest": directory_digest(task_root),
        "prompt_sha256": hashlib.sha256((task_root / PROMPT).read_bytes()).hexdigest(),
        "unnamed_aliases": sorted(
            alias for alias in interface.variables if not _mentions(body, alias)
        )
        if interface is not None
        else [],
    }
    bound = bound_literals(task_root, task, contract)
    if scan is None:
        # The finite graph exceeded its budget. The source text then gives an
        # upper bound: it lists every literal and field that any value can
        # hold, including values of hidden variables.
        literals, fields = scan_source_text(source_texts(task_root, task))
    else:
        _, literals, fields = scan
    record.update(
        {
            "graph": "complete" if scan is not None else "source_text",
            "reachable_states": scan[0] if scan is not None else None,
            "bound_literals": sorted(
                literal
                for literal in literals
                if literal in bound and _mentions(body, bound[literal])
            ),
            "unstated_literals": {
                literal: sorted(aliases)
                for literal, aliases in sorted(literals.items())
                if not _stated_literal(body, literal)
                and not (literal in bound and _mentions(body, bound[literal]))
            },
            "literals_by_alias": {
                alias: sorted(
                    literal for literal, owners in literals.items() if alias in owners
                )
                for alias in sorted({a for owners in literals.values() for a in owners})
            },
            "fields_by_alias": {
                alias: sorted(
                    field for field, owners in fields.items() if alias in owners
                )
                for alias in sorted({a for owners in fields.values() for a in owners})
            },
            "unstated_fields": {
                field: sorted(aliases)
                for field, aliases in sorted(fields.items())
                if not _stated_literal(body, f'"{field}"')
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
