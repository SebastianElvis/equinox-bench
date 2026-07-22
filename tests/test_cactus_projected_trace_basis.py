from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASIS = ROOT / "breadth-tasks/cactus-double-buffer/projected-trace-basis.json"


def test_cactus_positive_traces_cover_every_exact_source_action() -> None:
    payload = json.loads(BASIS.read_text(encoding="utf-8"))
    graph = payload["projected_graph"]
    traces = payload["positive_traces"]
    coverage = payload["positive_trace_coverage"]

    assert payload["task_id"] == "cactus-double-buffer"
    assert payload["diagnostic_only"] is True
    assert payload["official_pass"] is None
    assert payload["exhaustion"] == {
        "distinct_raw_states": 4904,
        "search_depth": 48,
        "states_generated": 9026,
        "states_left_on_queue": 0,
    }
    assert len(graph["states"]) == payload["exhaustion"]["distinct_raw_states"]
    assert len(traces) == 20
    assert payload["trace_shortfall"] == 0
    assert coverage["all_projected_actions_covered"] is True
    assert set(coverage["actions"]) == set(graph["actions"])
    assert coverage["action_count"] == len(graph["actions"]) == 12
    assert coverage["maximum_selected_depth"] <= payload["limits"]["max_trace_depth"]

    states = {item["state_id"]: item["values"] for item in graph["states"]}
    edges = {
        (item["from_state_id"], item["action"], item["to_state_id"])
        for item in graph["edges"]
    }
    covered = set()
    signatures = set()
    for trace in traces:
        assert trace["initial_state_id"] in graph["initial_state_ids"]
        previous = trace["initial_state_id"]
        signature = json.dumps(trace["steps"], sort_keys=True)
        assert signature not in signatures
        signatures.add(signature)
        for step in trace["steps"]:
            assert step["from_state_id"] == previous
            assert (step["from_state_id"], step["action"], step["to_state_id"]) in edges
            assert step["post"] == states[step["to_state_id"]]
            covered.add(step["action"])
            previous = step["to_state_id"]
    assert covered == set(graph["actions"])


def test_cactus_trace_provenance_hashes_are_current() -> None:
    payload = json.loads(BASIS.read_text(encoding="utf-8"))
    provenance = payload["provenance"]
    references = [
        provenance["extractor"],
        provenance["trace_selection"],
        provenance["manifest"],
        provenance["semantic_contract"],
        provenance["semantic_small_config"],
        provenance["finite_evaluation_dossier"],
        *provenance["source_modules"],
    ]
    for reference in references:
        path = ROOT / reference["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == reference["sha256"]
