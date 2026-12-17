"""Copy a pinned source closure into one candidate under the public names.

The evaluator controls need a candidate that has the source behavior. This
module copies the source text and edits only the positions that SANY reports.
It never searches the text for a name. It raises an error when a position does
not hold the expected name, or when the copy declares other state variables.

The copy holds the source text. It does not instantiate the source root,
because the two sides of the comparison would then share each definition. An
INSTANCE statement that the source itself contains stays in the copy.
"""

from __future__ import annotations

import tempfile
from collections.abc import Sequence
from pathlib import Path

from tla_toolkit.positions import ModuleText, Positions, read_positions
from tla_toolkit.semantics import Definition, read_module

from ..models import TaskSpec
from .behavior import ObservableBehaviorContract
from .modules import declared_module_name, dependency_closure

#: The source can define `Init` or `Next` for another behavior. The copy keeps
#: that definition under this prefix.
SOURCE_DEFINITION_PREFIX = "TlaAgentBenchSource"


def source_closure_paths(task: TaskSpec, package_root: Path) -> list[Path]:
    """Return each module that the pinned source root reaches, but not the root."""

    checkout = package_root / "upstream"
    root = (checkout / task.source_record.root).resolve()
    return [
        path
        for path in dependency_closure(
            checkout,
            task.source_record.root,
            module_search_paths=task.source_record.module_search_paths,
        )
        if path.resolve() != root
    ]


class _ModuleEditor:
    """Apply position edits to one module and return its body.

    TLA+ reads the column of each junction bullet, so a longer or shorter name
    can change the meaning of the text after it. The editor therefore moves
    every token of the module through one column map. Two tokens that start in
    the same column still do, and the order of the columns does not change.
    """

    def __init__(self, text: str, module: ModuleText) -> None:
        self.module = module
        self.lines = text.split("\n")
        self.tokens = {
            (line, column): length for line, column, length in module.tokens
        }
        self.edits: dict[tuple[int, int], str] = {}

    def _text(self, line: int, column: int) -> str:
        length = self.tokens.get((line, column), 0)
        return self.lines[line - 1][column - 1 : column - 1 + length]

    def replace(self, line: int, column: int, name: str, new: str) -> None:
        found = self._text(line, column)
        if found != name:
            raise ValueError(
                f"source position {line}:{column} holds {found!r}, not {name!r}"
            )
        self.edits[(line, column)] = new

    def append(self, line: int, column: int, new: str) -> None:
        found = self._text(line, column)
        if not found:
            raise ValueError(f"source position {line}:{column} holds no token")
        self.edits[(line, column)] = found + new

    def _column_map(self) -> list[int]:
        """Return the new column of each source column, from column 1."""

        width = max((len(line) for line in self.lines), default=0) + 2
        wide: dict[int, list[tuple[int, int]]] = {}
        for (line, column), new in self.edits.items():
            end = column + self.tokens[(line, column)]
            wide.setdefault(end, []).append((column, len(new)))
        columns = [0, 1]
        for column in range(2, width + 1):
            columns.append(
                max(
                    columns[column - 1] + 1,
                    *(columns[start] + size for start, size in wide.get(column, [])),
                )
                if column in wide
                else columns[column - 1] + 1
            )
        return columns

    def body(self) -> str:
        if not self.edits:
            return _selected_body(self.lines, self.module)
        columns = self._column_map()
        starts: dict[int, list[int]] = {}
        for line, column in self.tokens:
            starts.setdefault(line, []).append(column)
        (first, first_column), (last, last_column) = self.module.body, self.module.end
        rendered = []
        for number in range(first, last + 1):
            low = first_column + 1 if number == first else 1
            text = self.lines[number - 1]
            high = last_column - 1 if number == last else len(text)
            # A piece is one token, or the comment text between two tokens.
            pieces: list[tuple[int, str]] = []
            cursor = low
            for column in sorted(starts.get(number, [])):
                if not low <= column <= high:
                    continue
                pieces.append((cursor, text[cursor - 1 : column - 1]))
                pieces.append(
                    (column, self.edits.get((number, column), self._text(number, column)))
                )
                cursor = column + self.tokens[(number, column)]
            pieces.append((cursor, text[cursor - 1 : high]))
            output = ""
            for column, piece in pieces:
                stripped = piece.lstrip()
                if stripped:
                    target = columns[column + len(piece) - len(stripped)]
                    output = output.ljust(target - 1) + stripped.rstrip()
            rendered.append(output)
        return "\n".join(rendered).strip("\n")


def _selected_body(lines: Sequence[str], module: ModuleText) -> str:
    """Return the text from the end of EXTENDS to the module end."""

    (first, first_column), (last, last_column) = module.body, module.end
    selected = list(lines[first - 1 : last])
    selected[-1] = selected[-1][: last_column - 1]
    selected[0] = selected[0][first_column:]
    return "\n".join(selected).strip("\n")


def _inlined_modules(positions: Positions, changed: set[str]) -> list[str]:
    """Return the extended modules that the copy must hold, in EXTENDS order.

    A module that declares or reads a state variable must move into the copy.
    So must each module that extends it. Another module stays in EXTENDS, so
    TLC keeps its Java overrides.
    """

    selected = set(changed)
    while True:
        added = {
            name
            for name, module in positions.modules.items()
            if name not in selected and selected.intersection(module.extends)
        }
        if not added:
            break
        selected |= added
    ordered: list[str] = []

    def visit(name: str) -> None:
        module = positions.modules.get(name)
        if module is None or name not in selected or name in ordered:
            return
        for base in module.extends:
            visit(base)
        ordered.append(name)

    visit(positions.root)
    return ordered


def copy_source_as_candidate(
    source: Path,
    contract: ObservableBehaviorContract,
    *,
    modules: Sequence[Path] = (),
) -> str:
    """Return the source behavior as one module with the public names.

    `modules` holds every other module of the source closure.
    """

    texts: dict[str, str] = {}
    for path in (source, *modules):
        # SANY counts a tab as the space up to the next multiple of 8 columns.
        text = path.read_text(encoding="utf-8").expandtabs(8)
        name = declared_module_name(text)
        if name is None:
            raise ValueError(f"source module has no header: {path.name}")
        if texts.setdefault(name, text) != text:
            raise ValueError(f"source module name is ambiguous: {name}")
    with tempfile.TemporaryDirectory(prefix="tlabench-source-copy-") as raw:
        work = Path(raw)
        for name, text in texts.items():
            (work / f"{name}.tla").write_text(text, encoding="utf-8")
        source_root = work / f"{contract.source_module}.tla"
        positions = read_positions(source_root)
        definitions = {
            item.name: item for item in read_module(source_root).root_module().definitions
        }
        candidate = _render(texts, positions, contract, definitions)
        copied = work / f"{contract.wrapper_module}.tla"
        copied.write_text(candidate, encoding="utf-8")
        # SANY must accept the copy, and the copy must declare the same state.
        variables = set(read_positions(copied).variables)
    expected = {contract.source_variables.get(name, name) for name in positions.variables}
    if variables != expected:
        raise ValueError(
            "the source copy declares other state variables: "
            + ", ".join(sorted(variables ^ expected))
        )
    return candidate


def _render(
    texts: dict[str, str],
    positions: Positions,
    contract: ObservableBehaviorContract,
    definitions: dict[str, Definition],
) -> str:
    renames = {
        name: alias
        for name, alias in contract.source_variables.items()
        if name != alias
    }
    additions: list[str] = []
    for path, name in (
        (contract.source_init_operator_path, contract.init_operator),
        (contract.source_next_operator_path, contract.next_operator),
    ):
        if not path or path == [name]:
            continue
        if name in definitions:
            renames[name] = SOURCE_DEFINITION_PREFIX + name
        head, *rest = map(str, path)
        additions.append(f"{name} == {'!'.join([renames.get(head, head), *rest])}")
    for source_name, alias in {
        **contract.source_operators,
        **contract.source_actions,
    }.items():
        if source_name == alias:
            continue
        if source_name not in definitions:
            raise ValueError(f"the source defines no operator {source_name}")
        declared = definitions[source_name].parameters
        names = [f"p{index}" for index in range(1, len(declared) + 1)]
        # An operator parameter keeps its arity in the head, as in `P(_)`.
        head = ", ".join(
            name + parameter[parameter.find("(") :] if "(" in parameter else name
            for name, parameter in zip(names, declared)
        )
        target = renames.get(source_name, source_name)
        additions.append(
            f"{alias}({head}) == {target}({', '.join(names)})"
            if names
            else f"{alias} == {target}"
        )

    editors = {
        name: _ModuleEditor(texts[name], module)
        for name, module in positions.modules.items()
        if name in texts
    }
    changed = {positions.root}
    for site in positions.sites:
        if site.name in positions.variables and site.module in editors:
            changed.add(site.module)
        if site.name not in renames:
            continue
        if site.module not in editors:
            raise ValueError(
                f"the source gets {site.name} from a module that it does not extend"
            )
        editors[site.module].replace(
            site.line, site.column, site.name, renames[site.name]
        )
        changed.add(site.module)
    statements: dict[tuple[str, int, int, bool], list[str]] = {}
    for item in positions.omitted:
        if item.value in renames:
            statements.setdefault(
                (item.module, item.line, item.column, item.has_with), []
            ).append(f"{item.name} <- {renames[item.value]}")
    for (module, line, column, has_with), substitutions in statements.items():
        rendered = ", ".join(substitutions)
        editors[module].append(
            line, column, f" {rendered}," if has_with else f" WITH {rendered}"
        )
        changed.add(module)

    inlined = _inlined_modules(positions, changed)
    extended = list(
        dict.fromkeys(
            base
            for name in inlined
            for base in positions.modules[name].extends
            if base not in inlined
        )
    )
    parts = [f"---- MODULE {contract.wrapper_module} ----"]
    if extended:
        parts.append(f"EXTENDS {', '.join(extended)}")
    parts += [editors[name].body() for name in inlined]
    parts += additions
    return "\n\n".join(parts) + "\n====\n"
