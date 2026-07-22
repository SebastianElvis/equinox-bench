from __future__ import annotations

import importlib.util
import hashlib
import json
from pathlib import Path

import pytest

from tla_agent_bench.projected_trace_basis import (
    RawEdge,
    RawGraph,
    enumerate_positive_traces,
    parse_dot_graph,
    project_graph,
)
from tla_agent_bench.trace_inclusion import observable_trace_inclusion


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/extract_projected_trace_basis.py"
EVIDENCE = ROOT / "trace-bases/auxiliary-variable-lock-small-v1.json"


def load_script():
    spec = importlib.util.spec_from_file_location("trace_extractor", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DOT = r'''strict digraph DiskGraph {
1 [label="/\\ obs = 0\n/\\ aux = \"a\"",style = filled]
2 [label="/\\ obs = 0\n/\\ aux = \"b\""]
3 [label="/\\ obs = 1\n/\\ aux = \"c\""]
1 -> 2 [label="Internal",color="black"];
2 -> 3 [label="Publish",color="black"];
3 -> 1 [label="Reset",color="black"];
}'''


def test_full_graph_is_existentially_projected_after_parsing() -> None:
    raw = parse_dot_graph(DOT)
    assert raw.initial == ("1",)
    assert raw.states["1"] == {"obs": "0", "aux": '"a"'}
    projected = project_graph(raw, ["obs"])
    assert len(projected["states"]) == 2
    assert len(projected["edges"]) == 3
    zero = next(item for item in projected["states"] if item["values"] == {"obs": "0"})
    zero_edges = [
        edge
        for edge in projected["edges"]
        if edge["from_state_id"] == zero["state_id"]
    ]
    assert {edge["action"] for edge in zero_edges} == {"Internal", "Publish"}


def test_trace_enumeration_is_deterministic_and_machine_derived() -> None:
    raw = parse_dot_graph(DOT)
    projected = project_graph(raw, ["obs"])
    first = enumerate_positive_traces(raw, projected, count=6, max_depth=6)
    second = enumerate_positive_traces(raw, projected, count=6, max_depth=6)
    assert first == second
    assert len(first) == 6
    assert first[0]["steps"][0]["action"] == "Internal"
    assert first[0]["steps"][0]["post"] == {"obs": "0"}
    assert all(trace["trace_id"].startswith("positive-") for trace in first)


def test_parser_and_projection_fail_closed() -> None:
    with pytest.raises(ValueError, match="no states or initial states"):
        parse_dot_graph("strict digraph DiskGraph {}")
    raw = parse_dot_graph(DOT)
    with pytest.raises(ValueError, match="omits observable variables"):
        project_graph(raw, ["missing"])


def _graph(
    states: dict[str, tuple[str, str]],
    initial: tuple[str, ...],
    edges: list[tuple[str, str, str]],
) -> RawGraph:
    return RawGraph(
        states={
            state_id: {"obs": observable, "aux": auxiliary}
            for state_id, (observable, auxiliary) in states.items()
        },
        initial=initial,
        edges=tuple(RawEdge(source, target, action) for source, target, action in edges),
    )


def test_trace_inclusion_epsilon_closes_multiple_hidden_target_steps() -> None:
    source = _graph(
        {"s0": ("0", "s0"), "s1": ("1", "s1")},
        ("s0",),
        [("s0", "s1", "Visible")],
    )
    target = _graph(
        {
            "t0": ("0", "t0"),
            "t1": ("0", "t1"),
            "t2": ("0", "t2"),
            "t3": ("1", "t3"),
        },
        ("t0",),
        [
            ("t0", "t1", "Hidden1"),
            ("t1", "t2", "Hidden2"),
            ("t2", "t3", "Visible"),
        ],
    )
    assert observable_trace_inclusion(
        source, target, ["obs"], allow_stuttering=True
    )["included"] is True
    strict = observable_trace_inclusion(
        source, target, ["obs"], allow_stuttering=False
    )
    assert strict["included"] is False
    assert strict["witness_depth"] == 1


def test_trace_inclusion_treats_source_hidden_steps_as_epsilon() -> None:
    source = _graph(
        {
            "s0": ("0", "s0"),
            "s1": ("0", "s1"),
            "s2": ("1", "s2"),
        },
        ("s0",),
        [("s0", "s1", "Hidden"), ("s1", "s2", "Visible")],
    )
    target = _graph(
        {"t0": ("0", "t0"), "t1": ("1", "t1")},
        ("t0",),
        [("t0", "t1", "Visible")],
    )
    result = observable_trace_inclusion(
        source, target, ["obs"], allow_stuttering=True
    )
    assert result["included"] is True


def test_trace_inclusion_preserves_hidden_state_correlation() -> None:
    source = _graph(
        {
            "s0": ("0", "s0"),
            "s1": ("1", "s1"),
            "s2": ("2", "s2"),
        },
        ("s0",),
        [("s0", "s1", "First"), ("s1", "s2", "Second")],
    )
    target = _graph(
        {
            "t0": ("0", "branch-a"),
            "t1": ("1", "dead"),
            "u1": ("1", "branch-b"),
            "u2": ("2", "done"),
        },
        ("t0", "u1"),
        [("t0", "t1", "First"), ("u1", "u2", "Second")],
    )
    result = observable_trace_inclusion(
        source, target, ["obs"], allow_stuttering=True
    )
    assert result["included"] is False
    assert result["witness_depth"] == 2


def test_trace_inclusion_keeps_all_nondeterministic_auxiliary_branches() -> None:
    source = _graph(
        {
            "s0": ("0", "s0"),
            "s1": ("1", "s1"),
            "s2": ("2", "s2"),
        },
        ("s0",),
        [("s0", "s1", "First"), ("s1", "s2", "Second")],
    )
    target = _graph(
        {
            "t0": ("0", "start"),
            "a": ("1", "dead"),
            "b": ("1", "live"),
            "c": ("2", "done"),
        },
        ("t0",),
        [
            ("t0", "a", "FirstA"),
            ("t0", "b", "FirstB"),
            ("b", "b", "HiddenCycle"),
            ("b", "c", "Second"),
        ],
    )
    assert observable_trace_inclusion(
        source, target, ["obs"], allow_stuttering=True
    )["included"] is True


def test_trace_inclusion_fails_closed_on_product_cap() -> None:
    source = _graph(
        {"s0": ("0", "s0"), "s1": ("1", "s1")},
        ("s0",),
        [("s0", "s1", "Visible")],
    )
    target = _graph(
        {"t0": ("0", "t0"), "t1": ("1", "t1")},
        ("t0",),
        [("t0", "t1", "Visible")],
    )
    result = observable_trace_inclusion(
        source,
        target,
        ["obs"],
        allow_stuttering=True,
        max_product_states=1,
    )
    assert result["included"] is None
    assert result["complete"] is False
    assert result["resource_limit"] == "max_product_states"


def test_single_variable_tlc_state_form_is_supported() -> None:
    raw = parse_dot_graph(
        'strict digraph DiskGraph {\n1 [label="chosen = {v1}",style = filled]\n}'
    )
    assert raw.states == {"1": {"chosen": "{v1}"}}


def test_wrapper_rejects_unsafe_override_modes() -> None:
    module = load_script()
    with pytest.raises(ValueError, match="does not safely support"):
        module.wrapper_text(
            {
                "oracle_module": "Root",
                "variables": ["x"],
                "nullary_operator_overrides": {"None": "None"},
            }
        )


def test_wrapper_does_not_redefine_root_exported_scope_operator() -> None:
    module = load_script()
    rendered = module.wrapper_text(
        {
            "oracle_module": "Root",
            "variables": ["x"],
            "config_scope_operators": {"FiniteNodes": "{n1, n2}"},
        },
        predefined_scope_operators={"FiniteNodes"},
    )
    assert "FiniteNodes ==" not in rendered


def test_extractor_rejects_oversized_promoted_graph_before_docker(
    tmp_path: Path,
) -> None:
    module = load_script()
    with pytest.raises(ValueError, match="exceeds max_states before execution"):
        module.extract(
            "auxiliary-variable-lock",
            output=tmp_path / "must-not-exist.json",
            trace_count=20,
            max_depth=12,
            max_states=1,
            timeout_seconds=120,
        )
    assert not (tmp_path / "must-not-exist.json").exists()


def test_frozen_upstream_demo_has_twenty_positive_traces() -> None:
    assert hashlib.sha256(EVIDENCE.read_bytes()).hexdigest() == (
        "5550f9911848c9608b594ac7fc317b01fc780c783901c6622cda78376c4f6d66"
    )
    payload = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    assert payload["task_id"] == "auxiliary-variable-lock"
    assert payload["diagnostic_only"] is True
    assert payload["official_pass"] is None
    assert payload["projection"] == {
        "variables": ["lock", "pc"],
        "auxiliary_state_semantics": (
            "exhaust_full_graph_then_existentially_merge_projection"
        ),
    }
    assert payload["exhaustion"] == {
        "states_generated": 21,
        "distinct_raw_states": 12,
        "search_depth": 5,
        "states_left_on_queue": 0,
    }
    assert len(payload["positive_traces"]) == 20
    assert payload["trace_shortfall"] == 0
    assert payload["claims"]["official_benchmark_pass"] is None
    extractor = payload["provenance"]["extractor"]
    assert extractor["sha256"] == hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
    library = ROOT / extractor["projection_library_path"]
    assert extractor["projection_library_sha256"] == hashlib.sha256(
        library.read_bytes()
    ).hexdigest()
    assert payload["provenance"]["toolchain"]["tla_tools_sha256"] == (
        "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
    )
    for name in (
        "manifest",
        "semantic_contract",
        "semantic_small_config",
        "finite_evaluation_dossier",
    ):
        evidence = payload["provenance"][name]
        assert evidence["sha256"] == hashlib.sha256(
            (ROOT / evidence["path"]).read_bytes()
        ).hexdigest()
    for module in payload["provenance"]["source_modules"]:
        assert module["sha256"] == hashlib.sha256(
            (ROOT / module["path"]).read_bytes()
        ).hexdigest()
