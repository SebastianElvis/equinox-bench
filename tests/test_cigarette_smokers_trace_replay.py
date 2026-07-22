import importlib.util
import json
from pathlib import Path

import yaml

from tla_agent_bench.traces import TraceCorpus


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "breadth-tasks/cigarette-smokers-synchronization"


def load_script(path: str, name: str):
    location = ROOT / path
    spec = importlib.util.spec_from_file_location(name, location)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load(name: str) -> dict:
    return json.loads((PACKAGE / name).read_text(encoding="utf-8"))


def test_cigarette_smokers_exact_trace_evidence_is_fresh() -> None:
    extractor = load_script(
        "scripts/extract_cigarette_smokers_trace_evidence.py", "cigarette_extractor_test"
    )
    positive, negative, action = extractor.rendered()
    assert (PACKAGE / "projected-trace-basis.json").read_bytes() == positive
    assert (PACKAGE / "negative-trace-basis.json").read_bytes() == negative
    assert (PACKAGE / "action-reachability.json").read_bytes() == action


def test_cigarette_smokers_exact_graph_and_action_counts() -> None:
    positive = load("projected-trace-basis.json")
    negative = load("negative-trace-basis.json")
    action = load("action-reachability.json")
    assert positive["diagnostic_only"] is True
    assert positive["official_pass"] is None
    assert positive["exhaustion"] == {
        "distinct_raw_states": 6,
        "search_depth": 2,
        "states_generated": 15,
        "states_left_on_queue": 0,
    }
    assert len(positive["projected_graph"]["states"]) == 6
    assert len(positive["projected_graph"]["edges"]) == 12
    assert positive["projected_graph"]["actions"] == ["startSmoking", "stopSmoking"]
    assert len(positive["positive_traces"]) == 20
    assert negative["diagnostic_only"] is True
    assert negative["official_pass"] is None
    assert len(negative["negative_traces"]) == 20
    assert negative["coverage"]["all_projected_actions_distinguished"] is True
    assert action["diagnostic_only"] is True
    assert action["official_pass"] is None
    assert [(item["name"], item["projected_edge_count"]) for item in action["source_actions"]] == [
        ("startSmoking", 3),
        ("stopSmoking", 9),
    ]
    assert action["coverage"]["every_required_action_reachable"] is True


def test_cigarette_smokers_trace_corpus_is_fresh_and_machine_validated() -> None:
    converter = load_script(
        "scripts/build_cigarette_smokers_trace_corpus.py", "cigarette_converter_test"
    )
    assert (PACKAGE / "trace-corpus.yaml").read_bytes() == converter.rendered(include_audit=True)
    corpus = TraceCorpus.model_validate(
        yaml.safe_load((PACKAGE / "trace-corpus.yaml").read_text(encoding="utf-8"))
    )
    assert len(corpus.witnesses) == 40
    assert sum(item.kind == "positive" for item in corpus.witnesses) == 20
    assert sum(item.kind == "negative" for item in corpus.witnesses) == 20
    assert all(item.machine_validated and item.audit_result_digest for item in corpus.witnesses)


def test_cigarette_smokers_replay_validates_all_exact_verdicts() -> None:
    audit = load("trace-replay-audit.json")
    assert audit["artifact_kind"] == "exact_source_projected_trace_replay_audit"
    assert audit["diagnostic_only"] is True
    assert audit["official_pass"] is None
    assert audit["summary"] == {
        "failed": [],
        "negative": 20,
        "positive": 20,
        "traces": 40,
        "validated": 40,
    }
    assert all(record["validated"] for record in audit["records"].values())
    assert all(
        record["trace_completed"] == (record["kind"] == "positive")
        for record in audit["records"].values()
    )
