from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "breadth-tasks/minimalstdlib-lockfree-skiplist-reclamation"


def load(name: str) -> dict:
    return json.loads((PACKAGE / name).read_text(encoding="utf-8"))


def test_exact_graph_and_positive_traces_cover_all_reachable_actions() -> None:
    basis = load("projected-trace-basis.json")
    graph = basis["projected_graph"]
    coverage = basis["positive_trace_coverage"]
    assert basis["task_id"] == "minimalstdlib-lockfree-skiplist-reclamation"
    assert basis["diagnostic_only"] is True
    assert basis["official_pass"] is None
    assert basis["exhaustion"] == {
        "distinct_raw_states": 12487,
        "search_depth": 55,
        "states_generated": 27609,
        "states_left_on_queue": 0,
    }
    assert len(graph["states"]) == 12487
    assert len(graph["edges"]) == 27608
    assert len(graph["actions"]) == 19
    assert len(basis["positive_traces"]) == 20
    assert [trace["trace_id"] for trace in basis["positive_traces"]] == [
        f"positive-{index:03d}" for index in range(1, 21)
    ]
    assert basis["trace_shortfall"] == 0
    assert coverage["all_projected_actions_covered"] is True
    assert set(coverage["actions"]) == set(graph["actions"])
    assert coverage["maximum_selected_depth"] == 13

    state_ids = {item["state_id"] for item in graph["states"]}
    edges = {
        (edge["from_state_id"], edge["action"], edge["to_state_id"])
        for edge in graph["edges"]
    }
    covered = set()
    for trace in basis["positive_traces"]:
        previous = trace["initial_state_id"]
        assert previous in graph["initial_state_ids"]
        for step in trace["steps"]:
            assert set(step) == {
                "action",
                "from_state_id",
                "post",
                "to_state_id",
            }
            assert step["from_state_id"] == previous
            assert step["to_state_id"] in state_ids
            assert (previous, step["action"], step["to_state_id"]) in edges
            covered.add(step["action"])
            previous = step["to_state_id"]
    assert covered == set(graph["actions"])


def test_negative_traces_change_only_the_final_exact_edge() -> None:
    positive = load("projected-trace-basis.json")
    negative = load("negative-trace-basis.json")
    edges = {
        (edge["from_state_id"], edge["action"], edge["to_state_id"])
        for edge in positive["projected_graph"]["edges"]
    }
    positive_by_id = {
        trace["trace_id"]: trace for trace in positive["positive_traces"]
    }
    assert len(negative["negative_traces"]) == 20
    assert [trace["trace_id"] for trace in negative["negative_traces"]] == [
        f"negative-{index:03d}" for index in range(1, 21)
    ]
    assert negative["coverage"]["all_projected_actions_distinguished"] is True
    for index, trace in enumerate(negative["negative_traces"], start=1):
        original = positive_by_id[f"positive-{index:03d}"]
        assert trace["steps"][:-1] == original["steps"][:-1]
        changed = trace["steps"][-1]
        assert set(trace) == {
            "expected_rejection",
            "initial_state_id",
            "steps",
            "trace_id",
        }
        original_last = original["steps"][-1]
        rejection = trace["expected_rejection"]
        assert rejection["step_index"] == len(original["steps"]) - 1
        assert rejection["source_state_id"] == original_last["from_state_id"]
        assert rejection["action"] == original_last["action"]
        assert rejection["valid_target_state_id"] == original_last["to_state_id"]
        assert rejection["invalid_target_state_id"] == changed["to_state_id"]
        assert rejection["valid_target_state_id"] != rejection["invalid_target_state_id"]
        assert changed["from_state_id"] == original_last["from_state_id"]
        assert changed["action"] == original_last["action"]
        assert changed["to_state_id"] != original_last["to_state_id"]
        assert (changed["from_state_id"], changed["action"], changed["to_state_id"]) not in edges


def test_action_reachability_is_fail_closed_and_source_derived() -> None:
    audit = load("action-reachability.json")
    coverage = audit["coverage"]
    assert audit["diagnostic_only"] is True
    assert audit["official_pass"] is None
    assert coverage["source_disjunct_count"] == 21
    assert coverage["reachable_disjunct_count"] == 19
    assert coverage["unreachable_actions"] == [
        "RemoveBottomStolenByOther",
        "RemoveMarkGotoRetry",
    ]
    assert coverage["every_reachable_action_has_positive_trace"] is True
    assert audit["identity_reconciliation"] == {
        "direct_next_states_generated": 27609,
        "distinct_state_graph_identical": True,
        "exact_scope_identical": True,
        "generated_state_delta": 12487,
        "identity_distinct_states": 12487,
        "identity_search_depth": 55,
        "identity_states_generated_per_direction": 40096,
        "reason": (
            "the identity wrapper adds one explicit UNCHANGED observableVars "
            "stuttering successor attempt per distinct state; the direct "
            "TraceNext graph omits that wrapper-only disjunct"
        ),
    }
    for item in audit["source_actions"]:
        if item["reachable_in_exact_graph"]:
            assert item["projected_edge_count"] > 0
            assert item["positive_trace_ids"]
        else:
            assert item["projected_edge_count"] == 0
            assert item["positive_trace_ids"] == []


def test_trace_artifact_provenance_hashes_are_current() -> None:
    for name in (
        "projected-trace-basis.json",
        "negative-trace-basis.json",
        "action-reachability.json",
    ):
        payload = load(name)
        references = payload["provenance"]
        for value in references.values():
            if not isinstance(value, dict) or "path" not in value:
                continue
            path = ROOT / value["path"]
            assert hashlib.sha256(path.read_bytes()).hexdigest() == value["sha256"]
