import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "breadth-tasks/armonik-task-processing-1"


def load_extractor():
    path = ROOT / "scripts/extract_armonik_task_processing_trace_evidence.py"
    spec = importlib.util.spec_from_file_location("armonik_trace_extractor_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load(name: str) -> dict:
    return json.loads((PACKAGE / name).read_text(encoding="utf-8"))


def test_armonik_trace_evidence_is_fresh_exact_extraction() -> None:
    positive, negative, action = load_extractor().rendered()
    assert (PACKAGE / "projected-trace-basis.json").read_bytes() == positive
    assert (PACKAGE / "negative-trace-basis.json").read_bytes() == negative
    assert (PACKAGE / "action-reachability.json").read_bytes() == action


def test_armonik_exact_graph_and_trace_counts_are_fail_closed() -> None:
    positive = load("projected-trace-basis.json")
    negative = load("negative-trace-basis.json")
    action = load("action-reachability.json")

    assert positive["diagnostic_only"] is True
    assert positive["official_pass"] is None
    assert positive["exhaustion"] == {
        "distinct_raw_states": 216,
        "search_depth": 6,
        "states_generated": 1123,
        "states_left_on_queue": 0,
    }
    assert len(positive["projected_graph"]["states"]) == 216
    assert len(positive["projected_graph"]["edges"]) == 1122
    assert positive["positive_trace_coverage"] == {
        "action_count": 8,
        "actions": [
            "AssignTasks",
            "DiscardTasks",
            "FinalizeTasks",
            "ProcessTasks",
            "RegisterTasks",
            "ReleaseTasks",
            "StageTasks",
            "Terminating",
        ],
        "all_projected_actions_covered": True,
        "maximum_selected_depth": 4,
        "trace_count": 20,
    }
    assert negative["diagnostic_only"] is True
    assert negative["official_pass"] is None
    assert negative["coverage"]["trace_count"] == 20
    assert negative["coverage"]["all_projected_actions_distinguished"] is True
    assert action["diagnostic_only"] is True
    assert action["official_pass"] is None
    assert action["coverage"]["source_disjunct_count"] == 8
    assert action["coverage"]["reachable_disjunct_count"] == 8
    assert action["coverage"]["every_required_action_reachable"] is True


def test_armonik_negative_steps_are_absent_from_exact_graph() -> None:
    positive = load("projected-trace-basis.json")
    negative = load("negative-trace-basis.json")
    edges = {
        (item["from_state_id"], item["action"], item["to_state_id"])
        for item in positive["projected_graph"]["edges"]
    }
    for trace in negative["negative_traces"]:
        rejection = trace["expected_rejection"]
        step = trace["steps"][rejection["step_index"]]
        assert (step["from_state_id"], step["action"], step["to_state_id"]) not in edges
        assert (
            step["from_state_id"],
            step["action"],
            rejection["valid_target_state_id"],
        ) in edges
