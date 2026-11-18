"""The observable-encoding release check reads values, not prose."""

from pathlib import Path

from tla_dataset_curator.observable_encoding import (
    _stated_literal,
    scan_source_text,
    scan_state_dump,
)


def test_state_dump_scan_attributes_tokens_to_observable_aliases(
    tmp_path: Path,
) -> None:
    dump = tmp_path / "Graph.dump"
    dump.write_text(
        "State 1:\n"
        '/\\ V1 = (n1 :> "cand" @@ n2 :> "lost")\n'
        "/\\ V2 = {[type |-> \"req\",\n"
        "         sndr |-> n1]}\n"
        '/\\ hidden = "internal"\n'
        "\n"
        "State 2:\n"
        '/\\ V1 = (n1 :> "won" @@ n2 :> "lost")\n'
        "/\\ V2 = {}\n"
        '/\\ hidden = "internal"\n',
        encoding="utf-8",
    )

    states, literals, fields = scan_state_dump(dump, {"election": "V1", "net": "V2"})

    assert states == 2
    assert literals == {
        '"cand"': {"V1"},
        '"lost"': {"V1"},
        '"won"': {"V1"},
        '"req"': {"V2"},
    }
    assert fields == {"type": {"V2"}, "sndr": {"V2"}}


def test_a_value_is_stated_only_as_a_whole_word() -> None:
    body = 'A node is a candidate. `V1` takes `"lost"` after a larger identity.'

    assert _stated_literal(body, '"lost"')
    assert not _stated_literal(body, '"cand"')
    assert _stated_literal(body, '"p1_OF_PROC"')


def test_source_text_scan_skips_function_constructors() -> None:
    text = (
        "F(seq) == [i \\in DOMAIN seq |-> i]\n"
        "G(l) == [ i \\in 1 .. l |-> 0]\n"
        'Msg == [type |-> "req", body |-> [x \\in S |-> 0]]\n'
        'Fail == Assert(FALSE, "a message with spaces")\n'
        '\\* note |-> "comment"\n'
    )

    literals, fields = scan_source_text([text])

    assert set(literals) == {'"req"'}
    assert set(fields) == {"type", "body"}
