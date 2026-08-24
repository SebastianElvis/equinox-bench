"""One TLA+ comment scanner serves every reader.

Three readers once removed comments in three different ways. Two were wrong.
A configuration that documented itself lost a real constant assignment, and a
package left the scored set because its authors wrote a comment between a
keyword and the name it introduces.
"""

from __future__ import annotations

from tla_toolkit.signatures import strip_comments, strip_comments_and_strings


def test_a_comment_may_sit_between_a_keyword_and_its_name() -> None:
    """`SPECIFICATION` and `Spec` need not share a line."""

    config = "SPECIFICATION\n    (* which flavour *)\n    Spec\n"

    stripped = strip_comments(config)

    assert "SPECIFICATION" in stripped
    assert "Spec" in stripped
    assert "which flavour" not in stripped


def test_a_string_keeps_a_block_comment_delimiter() -> None:
    """`(*` inside a string starts no comment, so later lines survive."""

    config = 'CONSTANTS\n    Sep = "a (* b"\n    Real = 1\n'

    stripped = strip_comments(config)

    assert 'Sep = "a (* b"' in stripped
    assert "Real = 1" in stripped


def test_a_string_keeps_a_line_comment_delimiter() -> None:
    r"""`\*` inside a string starts no comment."""

    config = 'CONSTANTS\n    Sep = "a \\* b"\n    Real = 1\n'

    stripped = strip_comments(config)

    assert "Real = 1" in stripped


def test_block_comments_nest() -> None:
    """TLA+ nests block comments, so the scanner counts depth."""

    text = "A == 1 (* outer (* inner *) still outer *) B == 2\n"

    stripped = strip_comments(text)

    assert "A == 1" in stripped
    assert "B == 2" in stripped
    assert "inner" not in stripped
    assert "still outer" not in stripped


def test_every_position_survives() -> None:
    """A blanked comment keeps its length, so a later index stays valid."""

    text = 'X == 1 \\* note\n(* two\nlines *)\nY == "s"\n'

    stripped = strip_comments(text)

    assert len(stripped) == len(text)
    assert stripped.count("\n") == text.count("\n")


def test_stripping_strings_blanks_the_value() -> None:
    """The other reader wants structure alone, so it blanks a string too."""

    text = 'Name == "value"\n'

    assert "value" not in strip_comments_and_strings(text)
    assert "value" in strip_comments(text)


def test_a_commented_constant_is_not_a_declaration() -> None:
    """A `CONSTANT` line inside a block comment declares nothing.

    Reading it both invents a constant and emits a stray `*)` into the
    rendered configuration, which TLC then refuses.
    """

    from tla_agent_bench.tla.behavior import extract_constant_config

    config = "INIT Init\n(*\nCONSTANT Hidden = 1\n*)\nNEXT Next\n"

    assert extract_constant_config(config) == ""


def test_a_trailing_comment_stays_out_of_a_constant_value() -> None:
    """A value carries no comment text into the model checker."""

    from tla_agent_bench.tla.behavior import (
        _simple_config_assignments,
        extract_constant_config,
    )

    config = "CONSTANTS\n  PRODUCERS = {p1, p2} \\* named literals\n"

    assignments = _simple_config_assignments(extract_constant_config(config))

    assert assignments["PRODUCERS"] == [("=", "{p1, p2}")]
