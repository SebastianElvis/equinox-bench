from tla_toolkit.trace_basis import RawEdge, RawGraph
from tla_toolkit.trace_inclusion import observable_trace_inclusion


def _graph(
    values: dict[str, int],
    initial: tuple[str, ...],
    edges: list[tuple[str, str, str]],
) -> RawGraph:
    return RawGraph(
        states={state: {"value": str(value)} for state, value in values.items()},
        initial=initial,
        edges=tuple(RawEdge(*edge) for edge in edges),
    )


def test_trace_inclusion_prunes_a_dominated_target_superset() -> None:
    source = _graph(
        {"s0": 0, "large": 1, "small": 2, "join": 3, "end": 4},
        ("s0",),
        [
            ("s0", "large", "a"),
            ("s0", "small", "b"),
            ("large", "join", "c"),
            ("small", "join", "d"),
            ("join", "end", "e"),
        ],
    )
    target = _graph(
        {
            "t0": 0,
            "large1": 1,
            "large2": 1,
            "small": 2,
            "join1": 3,
            "join2": 3,
            "end": 4,
        },
        ("t0",),
        [
            ("t0", "large1", "a1"),
            ("t0", "large2", "a2"),
            ("t0", "small", "b"),
            ("large1", "join1", "c1"),
            ("large2", "join2", "c2"),
            ("small", "join1", "d"),
            ("join1", "end", "e"),
            ("join2", "end", "e"),
        ],
    )

    result = observable_trace_inclusion(
        source,
        target,
        ["value"],
        allow_stuttering=False,
        max_product_states=6,
    )

    assert result["included"] is True
    assert result["complete"] is True
    assert result["pruned_product_states"] == 1
    assert result["active_product_states"] == 5


def test_trace_inclusion_keeps_a_counterexample_after_antichain_pruning() -> None:
    source = _graph(
        {"s0": 0, "large": 1, "small": 2, "join": 3, "end": 4},
        ("s0",),
        [
            ("s0", "large", "a"),
            ("s0", "small", "b"),
            ("large", "join", "c"),
            ("small", "join", "d"),
            ("join", "end", "e"),
        ],
    )
    target = _graph(
        {
            "t0": 0,
            "large1": 1,
            "large2": 1,
            "small": 2,
            "join1": 3,
            "join2": 3,
            "end": 4,
        },
        ("t0",),
        [
            ("t0", "large1", "a1"),
            ("t0", "large2", "a2"),
            ("t0", "small", "b"),
            ("large1", "join1", "c1"),
            ("large2", "join2", "c2"),
            ("small", "join1", "d"),
            ("join2", "end", "e"),
        ],
    )

    result = observable_trace_inclusion(
        source,
        target,
        ["value"],
        allow_stuttering=False,
        max_product_states=5,
    )

    assert result["included"] is False
    assert result["complete"] is True
    assert result["mismatch_kind"] == "transition"
    assert result["pruned_product_states"] == 1


def test_trace_inclusion_keeps_the_antichain_resource_limit() -> None:
    source = _graph(
        {"s0": 0, "left": 1, "right": 2},
        ("s0",),
        [("s0", "left", "a"), ("s0", "right", "b")],
    )
    target = _graph(
        {"t0": 0, "left": 1, "right": 2},
        ("t0",),
        [("t0", "left", "a"), ("t0", "right", "b")],
    )

    result = observable_trace_inclusion(
        source,
        target,
        ["value"],
        allow_stuttering=False,
        max_product_states=2,
    )

    assert result["included"] is None
    assert result["complete"] is False
    assert result["resource_limit"] == "max_product_states"
    assert result["active_product_states"] == 2


def test_trace_inclusion_caps_total_dominated_replacements() -> None:
    source_values = {"s0": 0, "join": 9}
    source_edges: list[tuple[str, str, str]] = []
    target_values = {"t0": 0}
    target_edges: list[tuple[str, str, str]] = []
    for index in range(1, 5):
        source_values[f"branch{index}"] = index
        source_edges.extend(
            [
                ("s0", f"branch{index}", f"a{index}"),
                (f"branch{index}", "join", f"b{index}"),
            ]
        )
        target_values[f"branch{index}"] = index
        target_edges.append(("t0", f"branch{index}", f"a{index}"))
        for target_index in range(1, 6 - index):
            target_values[f"join{target_index}"] = 9
            target_edges.append(
                (
                    f"branch{index}",
                    f"join{target_index}",
                    f"b{index}-{target_index}",
                )
            )
    source = _graph(source_values, ("s0",), source_edges)
    target = _graph(target_values, ("t0",), target_edges)

    result = observable_trace_inclusion(
        source,
        target,
        ["value"],
        allow_stuttering=False,
        max_product_states=7,
    )

    assert result["included"] is None
    assert result["complete"] is False
    assert result["resource_limit"] == "max_product_states"
    assert result["explored_product_states"] == 7
    assert result["active_product_states"] < 7
    assert result["pruned_product_states"] == 1


def test_structured_observations_compare_by_value() -> None:
    def included(left: str, right: str) -> bool:
        def graph(value: str) -> RawGraph:
            return RawGraph({"s": {"x": value}}, ("s",), ())

        result = observable_trace_inclusion(
            graph(left), graph(right), ["x"], allow_stuttering=True
        )
        return result["included"]

    left = '[a |-> {1, 2}, b |-> (r1 :> <<1, 2>> @@ r2 :> "a,b")]'
    right = '[b |-> (r2 :> "a,b" @@ r1 :> <<1, 2>>),\n a |-> {2, 1}]'
    assert included(left, right) and included(right, left)
    assert not included(left, right.replace("<<1, 2>>", "<<2, 1>>"))
    assert not included(left, right.replace('"a,b"', '"a, b"'))
    assert not included('"r1"', 'r1')
    assert not included('[a |-> 1, b |-> 2]', '[b |-> 1, a |-> 2]')
    assert included(" {2, 0, 1} ", "0..2")
    assert included("{ }", "1..0")
    assert included("[a |-> -2..0]", "[a |-> {-1, 0, -2}]")
    assert not included("{0, 2}", "0..2")
    assert not included("1..2000000000", "1..2000000001")
    assert not included("[a |-> 1]", "(a :> 1)")
    assert included('<<1, 2>>', '(2 :> 2 @@ 1 :> 1)')
    assert included('[a |-> 1]', '("a" :> 1)')
    assert included(r'[a |-> "x\", ]", b |-> {}]', r'[b |-> {}, a |-> "x\", ]"]')
    assert not included("{1, 2}", "{1, 2} trailing")
    assert not included("[a |-> 1, a |-> 2]", "[a |-> 2]")


def test_reordered_record_is_a_stuttering_step_only_when_allowed() -> None:
    before = {"x": "[a |-> 1, b |-> 2]"}
    after = {"x": "[b |-> 2, a |-> 1]"}
    source = RawGraph(
        {"s": before, "t": after}, ("s",), (RawEdge("s", "t", "Reorder"),)
    )
    target = RawGraph({"u": before}, ("u",), ())
    for stutter in (True, False):
        result = observable_trace_inclusion(
            source, target, ["x"], allow_stuttering=stutter
        )
        assert result["included"] is stutter
