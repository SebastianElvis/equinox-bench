"""The source copy must rename by declaration and keep the source meaning."""

from __future__ import annotations

from pathlib import Path

import pytest

from tla_agent_bench.tla.behavior import ObservableBehaviorContract
from tla_agent_bench.tla.source_copy import (
    SOURCE_DEFINITION_PREFIX,
    copy_source_as_candidate,
)


def _copy(
    tmp_path: Path,
    root: str,
    *others: str,
    variables: dict[str, str] | None = None,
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
    )


def _squeeze(text: str) -> str:
    """Drop the layout. The copy moves tokens, so only their order matters."""

    return "".join(text.split())


def test_a_record_label_and_a_field_are_not_variables(tmp_path: Path) -> None:
    candidate = (
        _copy(
            tmp_path,
            """---- MODULE Protocol ----
EXTENDS Naturals
VARIABLE value
Init == value = [tag |-> "value", value |-> 0]
Next == value' = [value EXCEPT !.value = value.value + 1]
====
""",
            variables={"value": "V1"},
        )
    )

    assert _squeeze('Init == V1 = [tag |-> "value", value |-> 0]') in _squeeze(candidate)
    assert _squeeze("V1' = [V1 EXCEPT !.value = V1.value + 1]") in _squeeze(candidate)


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
    squeezed = _squeeze(candidate)

    assert _squeeze("EXTENDS Naturals, TLC") in _squeeze(squeezed)
    assert _squeeze("Base") not in _squeeze(squeezed)
    assert _squeeze("[][Next]_V1 /\\ WF_V1(Next)") in _squeeze(squeezed)
    assert _squeeze("[x \\in DOMAIN V1 |-> 1..V1]") in _squeeze(squeezed)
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

    candidate = (
        _copy(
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
    )

    assert _squeeze("state") not in _squeeze(candidate)
    assert _squeeze(f"BY DEF {SOURCE_DEFINITION_PREFIX}Init") in _squeeze(candidate)
    assert _squeeze("Init == Start") in _squeeze(candidate)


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

    assert _squeeze("O1(p1, p2(_)) == Pick(p1, p2)") in _squeeze(candidate)
    assert _squeeze("A1 == Next") in _squeeze(candidate)


STATES = """---- MODULE States ----
VARIABLES state, pending
Ready == state /\\ pending
====
"""


def test_an_unknown_public_operator_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="defines no operator Missing"):
        _copy(
            tmp_path,
            "---- MODULE Protocol ----\nVARIABLE state\nInit == state = TRUE\n"
            "Next == UNCHANGED state\n====\n",
            source_operators={"Missing": "O1"},
        )
