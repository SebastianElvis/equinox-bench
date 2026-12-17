"""Copy a pinned source closure into one candidate under the public names.

The evaluator controls need a candidate that has the source behavior. This
module copies the source text and edits only the positions that SANY reports.
It never searches the text for a name. It raises an error when a position does
not hold the expected name, or when the copy declares other state variables.

The copy holds the source text. It does not instantiate the source root,
because the two sides of the comparison would then share each definition. For
the same reason, the copy holds the text of an unnamed INSTANCE that maps each
declaration to its own name. Another INSTANCE statement stays in the copy.
"""

from __future__ import annotations

import re
import tempfile
from collections.abc import Sequence
from pathlib import Path

from tla_toolkit.positions import (
    IdentityInstance,
    ModuleText,
    Positions,
    read_positions,
)
from tla_toolkit.semantics import Definition, read_module
from tla_toolkit.signatures import strip_comments

from .behavior import ObservableBehaviorContract
from .modules import declared_module_name

#: The copy keeps a source definition of `Init` or `Next` under this prefix
#: when the candidate must define the public name in another way.
SOURCE_DEFINITION_PREFIX = "TlaAgentBenchSource"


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


def _blank(lines: list[str], span: tuple[int, int, int, int]) -> None:
    """Replace one inclusive source range with spaces. Keep every column."""

    first, start, last, end = span
    for number in range(first, last + 1):
        text = lines[number - 1]
        low = start - 1 if number == first else 0
        high = end if number == last else len(text)
        lines[number - 1] = text[:low] + " " * (high - low) + text[high:]


def _inline_identity_instances(
    texts: dict[str, str], positions: Positions, work: Path
) -> bool:
    """Write the body of each identity INSTANCE in place of the statement.

    The enclosing module already has each declared name, so the declaration
    statements of the target go away. A module that the target extends becomes
    an INSTANCE statement when it has declarations, and the next call inlines
    it. A standard module keeps its statement. The result is False when no
    statement changed.
    """

    selected: dict[str, list[IdentityInstance]] = {}
    for item in positions.identity_instances:
        if item.target in texts and item.target not in positions.modules:
            selected.setdefault(item.module, []).append(item)
    for name, items in selected.items():
        module = positions.modules[name]
        lines = texts[name].split("\n")
        added: list[str] = []
        for item in sorted(items, reverse=True):
            target = read_positions(work / f"{item.target}.tla").modules[item.target]
            body = texts[item.target].split("\n")
            # A definition that the enclosing module repeats token for token
            # goes away too. SANY rejects the copy when two definitions differ.
            own = {tokens for _, tokens in module.operators}
            repeated = [span for span, tokens in target.operators if tokens in own]
            for span in (*target.declarations, *repeated):
                _blank(body, span)
            nested = []
            for base in target.extends:
                if base in texts and base not in positions.modules:
                    path = work / f"{base}.tla"
                    if read_positions(path).modules[base].declarations:
                        nested.append(f"INSTANCE {base}")
                        continue
                added.append(base)
            (first, column), (last, last_column) = target.body, target.end
            _blank(body, (first, 1, first, column))
            body[last - 1] = body[last - 1][: last_column - 1]
            tail = lines[item.end_line - 1][item.end_column :]
            lines[item.line - 1 : item.end_line] = [
                lines[item.line - 1][: item.column - 1],
                *nested,
                *body[first - 1 : last],
                " " * item.end_column + tail,
            ]
        extra = [base for base in dict.fromkeys(added) if base not in module.extends]
        if extra:
            line, column = module.body
            prefix = ", " if module.extends else "\nEXTENDS "
            text = lines[line - 1]
            lines[line - 1] = (
                f"{text[:column]}{prefix}{', '.join(extra)}\n"
                f"{' ' * column}{text[column:]}"
            )
        texts[name] = "\n".join(lines)
    return bool(selected)


def _flatten(positions: Positions, changed: set[str]) -> tuple[list[str], list[str]]:
    """Return the modules that stay in EXTENDS and the modules in the copy.

    A module that declares or reads a state variable must move into the copy.
    So must each module that extends it. Another module stays in EXTENDS, so
    TLC keeps its Java overrides. Both lists keep the source order.
    """

    inlined = set(changed)
    while True:
        added = {
            name
            for name, module in positions.modules.items()
            if name not in inlined and inlined.intersection(module.extends)
        }
        if not added:
            break
        inlined |= added
    extended: list[str] = []
    ordered: list[str] = []

    def visit(name: str) -> None:
        for base in positions.modules[name].extends:
            if base not in inlined:
                if base not in extended:
                    extended.append(base)
            elif base not in ordered:
                visit(base)
        ordered.append(name)

    visit(positions.root)
    return extended, ordered


def _source_text(path: Path) -> str:
    """Read one module with the columns that SANY counts."""

    original = path.read_text(encoding="utf-8")
    # SANY counts a tab as the space up to the next multiple of 8 columns, and
    # Java counts a character above U+FFFF as two columns.
    text = re.sub(r"[^\x00-\uffff]", "??", original.expandtabs(8))
    strings = re.compile(r'"(?:[^"\\\n]|\\.)*"')
    if strings.findall(strip_comments(original)) != strings.findall(
        strip_comments(text)
    ):
        raise ValueError(
            f"a string holds a tab or a character above U+FFFF: {path.name}"
        )
    return text


def copy_source_as_candidate(
    source: Path,
    contract: ObservableBehaviorContract,
    *,
    modules: Sequence[Path] = (),
    next_definition: str | None = None,
) -> str:
    """Return the source behavior as one module with the public names.

    `modules` holds every other module of the source closure. A negative
    control gives `next_definition`. That expression replaces the public
    next-state operator, and it can read the source operator under
    `SOURCE_DEFINITION_PREFIX`.
    """

    texts: dict[str, str] = {}
    for path in (source, *modules):
        text = _source_text(path)
        name = declared_module_name(text)
        if name is None:
            raise ValueError(f"source module has no header: {path.name}")
        if texts.setdefault(name, text) != text:
            raise ValueError(f"source module name is ambiguous: {name}")
    with tempfile.TemporaryDirectory(prefix="tlabench-source-copy-") as raw:
        work = Path(raw)
        source_root = work / f"{contract.source_module}.tla"

        def write() -> Positions:
            for name, text in texts.items():
                (work / f"{name}.tla").write_text(text, encoding="utf-8")
            return read_positions(source_root)

        original = positions = write()
        while _inline_identity_instances(texts, positions, work):
            positions = write()
        definitions = {
            item.name: item for item in read_module(source_root).root_module().definitions
        }
        candidate = _render(
            texts, positions, contract, definitions, next_definition
        )
        copied = work / f"{contract.wrapper_module}.tla"
        copied.write_text(candidate, encoding="utf-8")
        # SANY must accept the copy, and the copy must declare the same state.
        # `read_module` gives no error for a semantic error, so do not use it.
        result = read_positions(copied)
    # One module has one name space. A LOCAL name of a source module can then
    # hide another definition, and SANY gives only a warning.
    hidden = result.repeated - {
        contract.source_variables.get(name, name) for name in original.repeated
    }
    if hidden:
        raise ValueError(
            "the source copy defines a name twice: " + ", ".join(sorted(hidden))
        )
    variables = set(result.variables)
    expected = {contract.source_variables.get(name, name) for name in original.variables}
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
    next_definition: str | None,
) -> str:
    renames = {
        name: alias
        for name, alias in contract.source_variables.items()
        if name != alias
    }
    additions: list[str] = []
    replaced: list[str] = []
    for path, name, replacement in (
        (contract.source_init_operator_path, contract.init_operator, None),
        (contract.source_next_operator_path, contract.next_operator, next_definition),
    ):
        own = [str(item) for item in path or [name]]
        if own == [name] and replacement is None:
            continue
        if name in definitions:
            renames[name] = SOURCE_DEFINITION_PREFIX + name
        source_path = "!".join([renames.get(own[0], own[0]), *own[1:]])
        if replacement is None:
            additions.append(f"{name} == {source_path}")
            continue
        reserved = SOURCE_DEFINITION_PREFIX + name
        if source_path != reserved:
            additions.append(f"{reserved} == {source_path}")
        replaced.append(f"{name} ==\n{replacement}")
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

    extended, inlined = _flatten(positions, changed)
    # The public configuration can name an operator that the candidate must
    # import, such as `IsFiniteSet`. The source does not always import it.
    if set(contract.config_scope_exported_operators) - definitions.keys():
        extended += [
            base for base in contract.config_scope_extends if base not in extended
        ]
    parts = [f"---- MODULE {contract.wrapper_module} ----"]
    if extended:
        parts.append(f"EXTENDS {', '.join(extended)}")
    parts += [editors[name].body() for name in inlined]
    # TLA+ needs a definition before its first use, and a replacement can use
    # each public alias.
    parts += additions + replaced
    return "\n\n".join(parts) + "\n====\n"
