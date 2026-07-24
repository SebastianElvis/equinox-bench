from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
POSITIVE = ROOT / "dataset/tasks/cactus-double-buffer/projected-trace-basis.json"
NEGATIVE = ROOT / "dataset/tasks/cactus-double-buffer/negative-trace-basis.json"


def test_cactus_negative_traces_have_exact_prefix_and_one_absent_step() -> None:
    positive = json.loads(POSITIVE.read_text(encoding="utf-8"))
    negative = json.loads(NEGATIVE.read_text(encoding="utf-8"))
    graph = positive["projected_graph"]
    states = {item["state_id"]: item["values"] for item in graph["states"]}
    edges = {
        (item["from_state_id"], item["action"], item["to_state_id"])
        for item in graph["edges"]
    }

    assert negative["task_id"] == "cactus-double-buffer"
    assert negative["diagnostic_only"] is True
    assert negative["official_pass"] is None
    assert len(negative["negative_traces"]) == 20
    assert set(negative["coverage"]["actions"]) == set(graph["actions"])
    assert negative["coverage"]["all_projected_actions_distinguished"] is True

    distinguished = set()
    positive_by_id = {
        trace["trace_id"]: trace for trace in positive["positive_traces"]
    }
    for index, trace in enumerate(negative["negative_traces"], start=1):
        original = positive_by_id[f"positive-{index:03d}"]
        rejection = trace["expected_rejection"]
        assert rejection["step_index"] == len(trace["steps"]) - 1
        assert trace["steps"][:-1] == original["steps"][:-1]
        original_last = original["steps"][-1]
        changed = trace["steps"][-1]
        assert rejection["source_state_id"] == original_last["from_state_id"]
        assert rejection["action"] == original_last["action"]
        assert rejection["valid_target_state_id"] == original_last["to_state_id"]
        assert rejection["invalid_target_state_id"] == changed["to_state_id"]
        assert rejection["valid_target_state_id"] != rejection["invalid_target_state_id"]
        previous = trace["initial_state_id"]
        for index, step in enumerate(trace["steps"]):
            edge = (step["from_state_id"], step["action"], step["to_state_id"])
            assert step["from_state_id"] == previous
            assert step["post"] == states[step["to_state_id"]]
            if index < rejection["step_index"]:
                assert edge in edges
            else:
                assert edge not in edges
                assert rejection["source_state_id"] == step["from_state_id"]
                assert rejection["action"] == step["action"]
                assert rejection["invalid_target_state_id"] == step["to_state_id"]
                distinguished.add(step["action"])
            previous = step["to_state_id"]
    assert distinguished == set(graph["actions"])


def test_cactus_negative_trace_provenance_hashes_are_current() -> None:
    payload = json.loads(NEGATIVE.read_text(encoding="utf-8"))
    for reference in payload["provenance"].values():
        path = ROOT / reference["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == reference["sha256"]
