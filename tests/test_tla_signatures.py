from tla_agent_bench.tla.signatures import parse_signature, parse_module_interface


def test_parse_module_interface_ignores_comments_strings_and_nested_modules() -> None:
    module_interface = parse_module_interface(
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

    assert module_interface["supported"] is True
    assert module_interface["constants"] == ["Nil", "Nodes"]
    assert module_interface["variables"] == ["messages", "state"]
    assert module_interface["operators"] == [
        ("Init", 0),
        ("ModelAssumption", 0),
        ("Next", 0),
        ("Step", 2),
        ("Text", 0),
    ]


def test_parse_signature_uses_name_and_arity() -> None:
    assert parse_signature("Deliver(node, message)") == ("Deliver", 2)
    assert parse_signature("Init") == ("Init", 0)
