from tla_agent_bench.tla.surface import parse_signature, parse_top_level_api


def test_parse_top_level_api_ignores_comments_strings_and_nested_modules() -> None:
    surface = parse_top_level_api(
        b'''---- MODULE Solution ----
CONSTANTS Nodes, Nil
VARIABLES state, messages
ASSUMPTION ModelAssumption == Nodes /= {}
\\* Fake(x) == TRUE
Text == "AlsoFake(y) == TRUE"
Init == state = Nil
Step(node, value) == state' = value
---- MODULE Inner ----
Hidden == TRUE
====
Next == \\E node \\in Nodes : Step(node, Nil)
====
'''
    )

    assert surface["supported"] is True
    assert surface["constants"] == ["Nil", "Nodes"]
    assert surface["variables"] == ["messages", "state"]
    assert surface["operators"] == [
        ("Init", 0),
        ("ModelAssumption", 0),
        ("Next", 0),
        ("Step", 2),
        ("Text", 0),
    ]


def test_parse_signature_uses_name_and_arity() -> None:
    assert parse_signature("Deliver(node, message)") == ("Deliver", 2)
    assert parse_signature("Init") == ("Init", 0)
