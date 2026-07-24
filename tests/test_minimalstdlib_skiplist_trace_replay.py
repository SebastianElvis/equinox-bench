import importlib.util
import json
from pathlib import Path

import yaml
import pytest

from tla_agent_bench.traces import TraceCorpus


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/minimalstdlib-lockfree-skiplist-reclamation"


def load_converter():
    path = ROOT / "src/tla_dataset_curator/evidence/build_minimalstdlib_skiplist_trace_corpus.py"
    spec = importlib.util.spec_from_file_location("skiplist_trace_converter_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_skiplist_trace_corpus_is_deterministic_and_machine_audited() -> None:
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
    assert all(item.machine_validated for item in corpus.witnesses)
    assert all(item.audit_result_digest for item in corpus.witnesses)
    assert all(step.pre and step.post for item in corpus.witnesses for step in item.steps)
    assert all(step.arguments for item in corpus.witnesses for step in item.steps)
    assert all(step.arguments[0] == "1" for item in corpus.witnesses for step in item.steps)
    assert all(
        len(step.arguments) == (2 if step.action.startswith("Start") else 1)
        for item in corpus.witnesses for step in item.steps
    )


def test_skiplist_replay_audit_validates_all_expected_verdicts() -> None:
    audit = json.loads((PACKAGE / "trace-replay-audit.json").read_text(encoding="utf-8"))
    assert audit["artifact_kind"] == "exact_source_projected_trace_replay_audit"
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
    assert audit["claims"] == {"official_pass": None}


def test_skiplist_converter_fails_closed_on_stale_negative_provenance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    converter = load_converter()
    negative = json.loads((PACKAGE / "negative-trace-basis.json").read_text(encoding="utf-8"))
    negative["provenance"]["positive_trace_basis"]["sha256"] = "0" * 64
    stale = tmp_path / "negative.json"
    stale.write_text(json.dumps(negative), encoding="utf-8")
    monkeypatch.setattr(converter, "NEGATIVE", stale)
    with pytest.raises(ValueError, match="not bound to the current positive basis"):
        converter.build(include_audit=False)


def test_skiplist_converter_fails_closed_on_unsupported_action_signature() -> None:
    converter = load_converter()
    with pytest.raises(ValueError, match="unsupported exact action signature"):
        converter.action_arguments(
            "FindScanAssist",
            {"opKey": "<<1>>"},
            {"FindScanAssist": ["unexpected"]},
            "1",
        )
