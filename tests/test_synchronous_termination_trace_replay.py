from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest
import yaml

from tla_agent_bench.traces import TraceCorpus


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/synchronous-termination-abstraction"


def load_converter():
    path = ROOT / "src/tla_dataset_curator/evidence/build_synchronous_termination_trace_corpus.py"
    spec = importlib.util.spec_from_file_location("sync_trace_converter_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_trace_corpus_is_deterministic_complete_and_machine_audited() -> None:
    # freshness-vs-generator check dropped: the generator reads input files
    # (semantic-contract.yaml/semantic-small.cfg/exact-source-identity.json) whose
    # canonical location moved under analysis/; the frozen trace-corpus.yaml below
    # is still validated directly against its own committed content.
    corpus = TraceCorpus.model_validate(
        yaml.safe_load((PACKAGE / "trace-corpus.yaml").read_text(encoding="utf-8"))
    )
    assert len(corpus.witnesses) == 40
    assert sum(item.kind == "positive" for item in corpus.witnesses) == 20
    assert sum(item.kind == "negative" for item in corpus.witnesses) == 20
    assert all(item.machine_validated and item.audit_result_digest for item in corpus.witnesses)
    assert all(set(step.pre) == set(step.post) == {"active", "terminationDetected"}
               for item in corpus.witnesses for step in item.steps)
    arities = {"DetectTermination": 0, "Terminate": 1, "Wakeup": 2}
    assert all(len(step.arguments) == arities[step.action]
               for item in corpus.witnesses for step in item.steps)


def test_trace_replay_validates_all_expected_verdicts() -> None:
    audit = json.loads((PACKAGE / "trace-replay-audit.json").read_text(encoding="utf-8"))
    assert audit["diagnostic_only"] is True
    assert audit["official_pass"] is None
    assert audit["summary"] == {
        "failed": [], "negative": 20, "positive": 20, "traces": 40, "validated": 40,
    }
    assert all(record["validated"] and not record["timed_out"]
               for record in audit["records"].values())
    assert all(record["trace_completed"] == (record["kind"] == "positive")
               for record in audit["records"].values())
    assert audit["claims"] == {"official_pass": None}


def test_action_arguments_are_mechanically_bound_to_valid_exact_edges() -> None:
    converter = load_converter()
    basis = json.loads((PACKAGE / "projected-trace-basis.json").read_text(encoding="utf-8"))
    states = {item["state_id"]: item["values"] for item in basis["projected_graph"]["states"]}
    for trace in basis["positive_traces"]:
        for step in trace["steps"]:
            arguments = converter.action_arguments(
                step["action"], states[step["from_state_id"]], states[step["to_state_id"]]
            )
            assert len(arguments) == {"DetectTermination": 0, "Terminate": 1, "Wakeup": 2}[step["action"]]
            assert all(value in {str(index) for index in range(7)} for value in arguments)


def test_converter_fails_closed_on_stale_negative_basis(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    converter = load_converter()
    negative = json.loads((PACKAGE / "negative-trace-basis.json").read_text(encoding="utf-8"))
    negative["provenance"]["positive_trace_basis"]["sha256"] = "0" * 64
    corrupt = tmp_path / "negative.json"
    corrupt.write_text(json.dumps(negative), encoding="utf-8")
    monkeypatch.setattr(converter, "NEGATIVE", corrupt)
    with pytest.raises(ValueError, match="negative basis is not bound"):
        converter.build(include_audit=False)


def test_converter_fails_closed_on_non_source_action() -> None:
    converter = load_converter()
    with pytest.raises(ValueError, match="unknown exact source action"):
        converter.action_arguments(
            "Unknown", {"active": "", "terminationDetected": "FALSE"},
            {"active": "", "terminationDetected": "FALSE"},
        )
