"""Source-derived negative controls for the two behavior checks.

Each control is an ordinary submission. It copies the pinned source under the
public names and changes only the next-state operator. The scorer uses the
unchanged task package, so a control passes through the same checks as a
candidate. The controls never modify an imported source file.

- `omit_nonstuttering_behavior` has only stuttering steps. The
  required-behavior check (G4) must reject it.
- `add_foreign_step` adds a step from each state in which one variable still
  has its initial value. The step gives it another value of the same type. The
  extra-behavior check (G5) must reject it. The same type matters: TLC stops
  with an evaluation error when it compares two types, and such an error
  proves no behavior difference.
"""

from __future__ import annotations

import re
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from tla_toolkit.toolchain import TlaToolchain
from tla_toolkit.trace_basis import parse_state_label

from .behavior import ObservableBehaviorContract, extract_constant_config
from .source_copy import SOURCE_DEFINITION_PREFIX, copy_source_as_candidate

#: A string and a number that no protocol uses.
FOREIGN_STRING = '"TlaAgentBenchControl"'
FOREIGN_NUMBER = 1000003
#: TLC compares the sizes of two sets or two sequences before it compares an
#: element. This many elements keep TLC from a comparison of two types.
FOREIGN_SIZE = 11


class BehaviorControl(StrEnum):
    """The two behavior differences that a negative control introduces."""

    OMIT_NONSTUTTERING_BEHAVIOR = "omit_nonstuttering_behavior"
    ADD_FOREIGN_STEP = "add_foreign_step"


@dataclass(frozen=True)
class ForeignValue:
    """An expression that changes one value and keeps its type."""

    #: A lower rank marks a change that is safer to compare and to detect.
    rank: int
    expression: str
    #: A predicate that holds after the change, or None when a source state
    #: can have the new value.
    marked: str | None
    #: A predicate that holds before the change and compares one type only, or
    #: None when the initial value has no literal.
    unchanged: str | None = None


def foreign_value(value: str, name: str) -> ForeignValue:
    """Return a change for the state expression `name`, which holds `value`.

    `value` is TLC output. The function follows the first element of a
    sequence, a record, or a function down to one simple value.
    """

    text = value.strip()
    literal = re.match(r'"(?:[^"\\]|\\.)*"', text)
    if literal:
        return ForeignValue(
            0,
            FOREIGN_STRING,
            f"{name} = {FOREIGN_STRING}",
            f"{name} = {literal.group(0)}",
        )
    if re.match(r"(TRUE|FALSE)\b", text):
        # A source step can make the same change, so this is the last choice.
        return ForeignValue(7, f"~{name}", None)
    number = re.match(r"(-?)(\d+)(?!\s*\.\.|\d)", text)
    if number:
        # A negative literal needs the module Integers, so give no predicate.
        return ForeignValue(
            2,
            str(FOREIGN_NUMBER),
            f"{name} = {FOREIGN_NUMBER}",
            None if number.group(1) else f"{name} = {number.group(2)}",
        )
    if re.match(r"<<\s*>>", text):
        return _collection(5, name, "<<", ">>")
    if text.startswith("<<"):
        return _element(text[2:], name, "1", f"1 \\in DOMAIN {name}")
    record = re.match(r"\[\s*([A-Za-z_]\w*)\s*\|->", text)
    if record:
        field = f'"{record.group(1)}"'
        return _element(
            text[record.end() :], name, field, f"{field} \\in DOMAIN {name}"
        )
    if text.startswith("("):
        inner = _first_function_value(text)
        key = f"CHOOSE controlKey \\in DOMAIN {name} : TRUE"
        return _element(inner, name, key, f"DOMAIN {name} # {{}}")
    if re.match(r"\{\s*\}", text):
        return _collection(6, name, "{", "}")
    if text.startswith("{") or re.match(r"-?\d+\s*\.\.", text):
        return _collection(4, name, "{", "}")
    if re.match(r"[A-Za-z_]\w*", text):
        # TLC compares an untyped model value with a value of any type.
        return ForeignValue(3, FOREIGN_STRING, None)
    raise ValueError(f"unsupported initial value: {text[:80]}")


def _collection(rank: int, name: str, opening: str, closing: str) -> ForeignValue:
    """Return a set or a sequence that is larger than a protocol value."""

    elements = ", ".join(
        f'{FOREIGN_STRING[:-1]}{index}"' for index in range(FOREIGN_SIZE)
    )
    expression = f"{opening}{elements}{closing}"
    return ForeignValue(rank, expression, f"{name} = {expression}")


def _element(value: str, name: str, key: str, defined: str) -> ForeignValue:
    inner = foreign_value(value, f"{name}[{key}]")

    def guarded(predicate: str | None) -> str | None:
        return None if predicate is None else f"({defined} /\\ {predicate})"

    return ForeignValue(
        inner.rank,
        f"[{name} EXCEPT ![{key}] = {inner.expression}]",
        guarded(inner.marked),
        guarded(inner.unchanged),
    )


def _first_function_value(text: str) -> str:
    """Return the text after the first `:>` of a printed TLC function."""

    depth = 0
    index = 0
    while index < len(text):
        if text[index] == '"':
            index = text.index('"', index + 1)
        elif text[index] in "([{":
            depth += 1
        elif text[index] in ")]}":
            depth -= 1
        elif depth == 1 and text.startswith(":>", index):
            return text[index + 2 :]
        index += 1
    raise ValueError(f"unsupported initial function: {text[:80]}")


def initial_state(
    source: Path,
    contract: ObservableBehaviorContract,
    public_config: str,
    toolchain: TlaToolchain,
    *,
    modules: Sequence[Path] = (),
    timeout_seconds: int = 120,
) -> dict[str, str]:
    """Return one initial source state, with the values that TLC prints."""

    variables = f"<<{', '.join(contract.variables)}>>"
    with tempfile.TemporaryDirectory(prefix="tlabench-control-state-") as raw:
        work = Path(raw)
        for path in modules:
            (work / path.name).write_bytes(path.read_bytes())
        (work / "Solution.tla").write_text(
            copy_source_as_candidate(
                source,
                contract,
                modules=modules,
                next_definition=f"    UNCHANGED {variables}",
            ),
            encoding="utf-8",
        )
        (work / "Solution.cfg").write_text(
            f"INIT {contract.init_operator}\nNEXT {contract.next_operator}\n\n"
            + extract_constant_config(public_config),
            encoding="utf-8",
        )
        result = toolchain.tlc(
            "Solution.tla",
            work,
            "Solution.cfg",
            timeout_seconds,
            check_deadlocks=False,
            dump_states="initial.dump",
        )
        dump = work / "initial.dump"
        if result.exit_code != 0 or not dump.is_file():
            raise ValueError("TLC did not print an initial state of the source copy")
        blocks = re.split(r"(?m)^State \d+:\s*$", dump.read_text(encoding="utf-8"))
    if len(blocks) < 2:
        raise ValueError("TLC printed no initial state")
    return parse_state_label(blocks[1].strip())


def _initial_operator(contract: ObservableBehaviorContract) -> str:
    return "!".join(
        map(str, contract.wrapper_init_operator_path or [contract.init_operator])
    )


def control_next_definition(
    control: BehaviorControl,
    contract: ObservableBehaviorContract,
    state: dict[str, str],
) -> str:
    """Return the next-state expression of one negative control."""

    if contract.wrapper_next_operator_path not in (None, [], [contract.next_operator]):
        raise ValueError("the adapter selects another candidate next-state operator")
    source_next = SOURCE_DEFINITION_PREFIX + contract.next_operator
    initial = _initial_operator(contract)
    # The stutter step keeps TLC from a deadlock report. Every contract that
    # the benchmark scores allows stuttering.
    stutter = f"UNCHANGED <<{', '.join(contract.variables)}>>"
    if control is BehaviorControl.OMIT_NONSTUTTERING_BEHAVIOR:
        return f"    {stutter}"
    changes = [
        (foreign_value(state[name], name), index, name)
        for index, name in enumerate(contract.variables)
    ]
    change, _, changed = min(changes, key=lambda item: (item[0].rank, item[1]))
    unchanged = [name for name in contract.variables if name != changed]
    # `Init` can compare two types in a later state, because a protocol can
    # change the type of a variable. A test of the changed value cannot.
    step = f"{change.unchanged or initial} /\\ {changed}' = {change.expression}" + (
        f" /\\ UNCHANGED <<{', '.join(unchanged)}>>" if unchanged else ""
    )
    # The added state needs no source step. Without this guard, TLC could
    # explore an unbounded set of states that the protocol does not have.
    guard = f"~({change.marked}) /\\ " if change.marked else ""
    return (
        f"    \\/ {guard}{source_next}\n"
        f"    \\/ {stutter}\n"
        f"    \\/ {step}"
    )
