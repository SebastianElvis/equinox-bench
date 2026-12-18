"""The source copy must rename by declaration and keep the source meaning."""

from __future__ import annotations

from pathlib import Path

import pytest

from tla_agent_bench.tla.behavior import ObservableBehaviorContract
from tla_agent_bench.tla.source_copy import (
    SOURCE_DEFINITION_PREFIX,
    _ModuleEditor,
    copy_source_as_candidate,
)
from tla_toolkit.positions import ModuleText


def _copy(
    tmp_path: Path,
    root: str,
    *others: str,
    variables: dict[str, str] | None = None,
    next_definition: str | None = None,
    **contract: object,
) -> str:
    """Write each module body, and copy the module `Protocol`."""

    paths = []
    for text in (root, *others):
        name = text.split("MODULE ", 1)[1].split()[0]
        path = tmp_path / f"{name}.tla"
        path.write_text(text, encoding="utf-8")
        paths.append(path)
    aliases = variables or {"state": "V1"}
    return copy_source_as_candidate(
        paths[0],
        ObservableBehaviorContract(
            source_module="Protocol",
            variables=sorted(aliases.values()),
            source_variables=aliases,
            **contract,
        ),
        modules=paths[1:],
        next_definition=next_definition,
    )


def _holds(candidate: str, expected: str) -> bool:
    """Compare without the layout. The copy moves tokens and keeps their order."""

    return "".join(expected.split()) in "".join(candidate.split())


def test_a_record_label_and_a_field_are_not_variables(tmp_path: Path) -> None:
    candidate = _copy(
        tmp_path,
        """---- MODULE Protocol ----
EXTENDS Naturals
VARIABLE value
Records == [tag : STRING, value : Nat]
Init == value = [tag |-> "value", value |-> 0]
Next == value' = [value EXCEPT !.value = value.value + 1]
====
""",
        variables={"value": "V1"},
    )

    assert _holds(candidate, 'Init == V1 = [tag |-> "value", value |-> 0]')
    assert _holds(candidate, "V1' = [V1 EXCEPT !.value = V1.value + 1]")
    assert _holds(candidate, "Records == [tag : STRING, value : Nat]")


def test_the_copy_holds_an_extended_module_that_declares_the_state(
    tmp_path: Path,
) -> None:
    """Each of these forms defeated a rename by regular expression."""

    candidate = _copy(
        tmp_path,
        "---- MODULE Protocol ----\nEXTENDS Base, TLC\nBound == state < 3\n====\n",
        """---- MODULE Base ----
EXTENDS Naturals
VARIABLE state
\\* one "quote in a comment
Init == state = 0
Next == state' = state + 1
Spec == Init /\\ [][Next]_state /\\ WF_state(Next)
Range == [x \\in DOMAIN state |-> 1..state]
====
""",
    )

    assert _holds(candidate, "EXTENDS Naturals, TLC")
    assert not _holds(candidate, "Base")
    assert _holds(candidate, "[][Next]_V1 /\\ WF_V1(Next)")
    assert _holds(candidate, "[x \\in DOMAIN V1 |-> 1..V1]")
    assert candidate.index("Init ==") < candidate.index("Bound ==")


def test_the_copy_holds_a_state_module_that_needs_no_rename(tmp_path: Path) -> None:
    candidate = _copy(
        tmp_path,
        "---- MODULE Protocol ----\nEXTENDS Base\n====\n",
        "---- MODULE Base ----\nCONSTANT Node\nVARIABLE state\n"
        "Init == state = Node\nNext == UNCHANGED state\n====\n",
        variables={"state": "state"},
    )

    assert "EXTENDS" not in candidate
    assert "CONSTANT Node" in candidate


def test_every_declaration_and_proof_reference_changes(tmp_path: Path) -> None:
    """SANY keeps one node for a repeated declaration, and none for a DEF item."""

    candidate = _copy(
        tmp_path,
        """---- MODULE Protocol ----
VARIABLE state
Init == state = TRUE
VARIABLES state
Start == state = FALSE
Next == state' = ~state
THEOREM Init => state
  BY DEF Init
====
""",
        source_init_operator_path=["Start"],
    )

    assert not _holds(candidate, "state")
    assert _holds(candidate, f"BY DEF {SOURCE_DEFINITION_PREFIX}Init")
    assert _holds(candidate, "Init == Start")


def test_public_aliases_keep_the_arity_of_an_operator_parameter(
    tmp_path: Path,
) -> None:
    candidate = _copy(
        tmp_path,
        """---- MODULE Protocol ----
VARIABLE state
Pick(S, P(_)) == CHOOSE x \\in S : P(x)
Init == state = TRUE
Next == state' = ~state
====
""",
        source_operators={"Pick": "O1"},
        source_actions={"Next": "A1"},
    )

    assert _holds(candidate, "O1(p1, p2(_)) == Pick(p1, p2)")
    assert _holds(candidate, "A1 == Next")


STATES = """---- MODULE States ----
VARIABLES state, pending
Ready == state /\\ pending
====
"""


@pytest.mark.parametrize(
    ("statement", "expected"),
    [
        (
            "Model == INSTANCE States",
            "Model == INSTANCE States WITH pending <- V2, state <- V1",
        ),
        (
            "Model == INSTANCE States WITH state <- ~state",
            "Model == INSTANCE States WITH pending <- V2, state <- ~V1",
        ),
        (
            "Model == LET Inner == INSTANCE States IN Inner!Ready",
            "LET Inner == INSTANCE States WITH pending <- V2, state <- V1 IN",
        ),
    ],
)
def test_an_implicit_substitution_becomes_explicit(
    tmp_path: Path, statement: str, expected: str
) -> None:
    candidate = _copy(
        tmp_path,
        f"""---- MODULE Protocol ----
VARIABLES state, pending
\\* INSTANCE States
{statement}
Init == state = TRUE /\\ pending = TRUE
Next == UNCHANGED <<state, pending>>
====
""",
        STATES,
        variables={"state": "V1", "pending": "V2"},
    )

    assert _holds(candidate, expected)


@pytest.mark.parametrize("alias", ["V1", "LongPublicAlias"])
def test_the_copy_keeps_the_columns_of_a_junction_list(
    tmp_path: Path, alias: str
) -> None:
    """A moved bullet changes the meaning of a junction list."""

    candidate = _copy(
        tmp_path,
        """---- MODULE Protocol ----
VARIABLE state
Init == state = TRUE
Next == IF state THEN \\/ state' = FALSE
                      \\/ state' = TRUE
        ELSE UNCHANGED state
====
""",
        variables={"state": alias},
    )
    first, second = candidate.splitlines()[-4:-2]

    assert first.index("\\/") == second.index("\\/")


def test_a_tab_keeps_the_column_that_sany_reads(tmp_path: Path) -> None:
    candidate = _copy(
        tmp_path,
        "---- MODULE Protocol ----\nVARIABLE\tstate\n"
        "Init\t== state = TRUE\nNext\t== \\/ state' = ~state\n"
        "\t   \\/ UNCHANGED\tstate\n====\n",
    )

    assert _holds(candidate, "Init == V1 = TRUE")
    assert "state" not in candidate


def test_the_root_definition_gives_the_arity_of_an_alias(tmp_path: Path) -> None:
    """An instantiated module can define the same name with another arity."""

    candidate = _copy(
        tmp_path,
        """---- MODULE Protocol ----
VARIABLE state
Other == INSTANCE Helpers
step(p) == state' = p
Init == state = TRUE
Next == step(TRUE)
====
""",
        "---- MODULE Helpers ----\nstep == TRUE\n====\n",
        source_actions={"step": "A1"},
    )

    assert "A1(p1) == step(p1)" in candidate
    assert _holds(candidate, "Other == INSTANCE Helpers step")


def test_a_name_that_two_extended_modules_define_is_an_error(tmp_path: Path) -> None:
    """`Own` reads the second `One`, but one module can hold only the first."""

    with pytest.raises(ValueError, match="the definition of 'One' conflicts with"):
        _copy(
            tmp_path,
            "---- MODULE Protocol ----\nEXTENDS First, Base\n"
            "Init == state = <<One, Own>>\nNext == UNCHANGED state\n====\n",
            "---- MODULE First ----\nOne == 1\n====\n",
            "---- MODULE Base ----\nEXTENDS Second\nVARIABLE state\n"
            "Own == One\n====\n",
            "---- MODULE Second ----\nOne == 2\n====\n",
        )


def test_a_public_alias_reads_an_unnamed_instance(tmp_path: Path) -> None:
    """The instantiated module gets its variables through EXTENDS."""

    candidate = _copy(
        tmp_path,
        "---- MODULE Protocol ----\nVARIABLES state, pending\nINSTANCE Theorems\n"
        "Init == state = TRUE /\\ pending = TRUE\n"
        "Next == UNCHANGED <<state, pending>>\n====\n",
        "---- MODULE Theorems ----\nEXTENDS States\nBoth(x) == Ready /\\ x\n====\n",
        STATES,
        variables={"state": "V1", "pending": "V2"},
        source_operators={"Ready": "O1", "Both": "O2"},
    )

    assert "INSTANCE" not in candidate
    assert _holds(candidate, "Ready == V1 /\\ V2")
    assert "O1 == Ready" in candidate
    assert "O2(p1) == Both(p1)" in candidate


def test_a_local_name_that_hides_another_definition_is_an_error(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError, match="defines a name twice: Size"):
        _copy(
            tmp_path,
            "---- MODULE Protocol ----\nEXTENDS Sizes, Base\n"
            "Init == state = <<Size, Own>>\nNext == UNCHANGED state\n====\n",
            "---- MODULE Sizes ----\nINSTANCE Helper WITH N <- 1\n====\n",
            "---- MODULE Base ----\nVARIABLE state\n"
            "LOCAL INSTANCE Helper WITH N <- 2\nOwn == Size\n====\n",
            "---- MODULE Helper ----\nCONSTANT N\nSize == N\n====\n",
        )


def test_code_on_the_extends_line_keeps_its_columns(tmp_path: Path) -> None:
    candidate = _copy(
        tmp_path,
        "---- MODULE Protocol ----\n"
        "EXTENDS Naturals Safe == /\\ FALSE\n"
        "                         /\\ FALSE => TRUE\n"
        "VARIABLE state\nInit == state = Safe\nNext == UNCHANGED state\n====\n",
        variables={"state": "state"},
    )
    lines = candidate.splitlines()
    first = next(index for index, line in enumerate(lines) if "Safe ==" in line)

    assert lines[first].index("/\\") == lines[first + 1].index("/\\")


@pytest.mark.parametrize("character", ["\t", "\U0001f600"])
def test_a_string_that_the_copy_would_change_is_an_error(
    tmp_path: Path, character: str
) -> None:
    with pytest.raises(ValueError, match="a string holds a tab or a character"):
        _copy(
            tmp_path,
            f'---- MODULE Protocol ----\nVARIABLE state\nName == "a{character}b"\n'
            "Init == state = TRUE\nNext == UNCHANGED state\n====\n",
        )


def test_a_wide_character_in_a_comment_keeps_the_columns(tmp_path: Path) -> None:
    candidate = _copy(
        tmp_path,
        "---- MODULE Protocol ----\nVARIABLE state\n"
        "Safe == (* \U0001f600\U0001f600 *) /\\ state\n"
        + " " * 19
        + "/\\ state => TRUE\n"
        "Init == state = TRUE\nNext == UNCHANGED state\n====\n",
        variables={"state": "LongPublicAlias"},
    )
    lines = candidate.splitlines()
    first = next(index for index, line in enumerate(lines) if "Safe ==" in line)

    assert lines[first].index("/\\") == lines[first + 1].index("/\\")


def test_a_wrong_position_is_an_error() -> None:
    module = ModuleText("Protocol", (), (1, 0), (2, 1), (), ((1, 1, 5),), ())

    with pytest.raises(ValueError, match="holds 'other', not 'state'"):
        _ModuleEditor("other\n====", module).replace(1, 1, "state", "V1")


def test_an_ambiguous_module_name_is_an_error(tmp_path: Path) -> None:
    source = tmp_path / "Protocol.tla"
    source.write_text("---- MODULE Protocol ----\n====\n", encoding="utf-8")
    other = tmp_path / "Copy.tla"
    other.write_text(
        "---- MODULE Protocol ----\nVARIABLE state\n====\n", encoding="utf-8"
    )

    with pytest.raises(ValueError, match="ambiguous: Protocol"):
        copy_source_as_candidate(
            source,
            ObservableBehaviorContract(source_module="Protocol", variables=["V1"]),
            modules=[other],
        )


def test_an_unknown_public_operator_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="defines no operator Missing"):
        _copy(
            tmp_path,
            "---- MODULE Protocol ----\nVARIABLE state\nInit == state = TRUE\n"
            "Next == UNCHANGED state\n====\n",
            source_operators={"Missing": "O1"},
        )


def test_an_identity_instance_moves_into_the_copy(tmp_path: Path) -> None:
    """The copy must not share the instantiated definitions with the source."""

    candidate = _copy(
        tmp_path,
        """---- MODULE Protocol ----
EXTENDS Naturals
Node == 1..2
VARIABLE state
vars == <<state>>
INSTANCE Base
====
""",
        """---- MODULE Base ----
EXTENDS FiniteSets
CONSTANT Node
VARIABLE state
vars == << state >>  \\* the same definition with another layout
Init == state = Cardinality(Node)
Next == UNCHANGED vars
====
""",
    )

    assert "INSTANCE" not in candidate
    assert "CONSTANT" not in candidate
    assert candidate.count("vars ==") == 1
    assert _holds(candidate, "Init == V1 = Cardinality(Node)")


def test_an_inlined_instance_keeps_the_columns(tmp_path: Path) -> None:
    candidate = _copy(
        tmp_path,
        "---- MODULE Protocol ----\nVARIABLE state\n"
        "INSTANCE Base Safe == /\\ FALSE\n"
        + " " * 22
        + "/\\ FALSE => TRUE\n====\n",
        "---- MODULE Base ----\n"
        "VARIABLE state Init == /\\ state = TRUE\n"
        + " " * 23
        + "/\\ TRUE\nNext == UNCHANGED state\n====\n",
    )
    lines = candidate.splitlines()

    for name in ("Init ==", "Safe =="):
        first = next(index for index, line in enumerate(lines) if name in line)
        assert lines[first].index("/\\") == lines[first + 1].index("/\\")


def test_two_different_definitions_of_one_name_are_an_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="SANY did not resolve"):
        _copy(
            tmp_path,
            "---- MODULE Protocol ----\nVARIABLE state\nOne == TRUE\n"
            "INSTANCE Base\n====\n",
            "---- MODULE Base ----\nVARIABLE state\nOne == FALSE\n"
            "Init == state = One\nNext == UNCHANGED state\n====\n",
        )


def test_a_replacement_reads_the_source_next_state_operator(tmp_path: Path) -> None:
    candidate = _copy(
        tmp_path,
        """---- MODULE Protocol ----
VARIABLE state
Init == state = TRUE
Next == state' = ~state
Spec == Init /\\ [][Next]_state
====
""",
        source_operators={"Init": "O1"},
        next_definition=f"    O1 /\\ {SOURCE_DEFINITION_PREFIX}Next",
    )

    assert _holds(candidate, f"{SOURCE_DEFINITION_PREFIX}Next == V1' = ~V1")
    assert _holds(candidate, f"[][{SOURCE_DEFINITION_PREFIX}Next]_V1")
    assert _holds(candidate, f"Next == O1 /\\ {SOURCE_DEFINITION_PREFIX}Next ====")
