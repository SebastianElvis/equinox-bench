import importlib.util
import json
from pathlib import Path

import yaml

from tla_agent_bench.traces import TraceCorpus


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/cactus-double-buffer"


def load_converter():
    path = ROOT / "src/tla_dataset_curator/evidence/build_cactus_trace_corpus.py"
    spec = importlib.util.spec_from_file_location("cactus_trace_converter_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_cactus_trace_corpus_is_deterministic_and_machine_audited() -> None:
    converter = load_converter()
    assert (PACKAGE / "trace-corpus.yaml").read_bytes() == converter.rendered(include_audit=True)
    corpus = TraceCorpus.model_validate(
        yaml.safe_load((PACKAGE / "trace-corpus.yaml").read_text(encoding="utf-8"))
    )
    assert len(corpus.witnesses) == 40
    assert sum(item.kind == "positive" for item in corpus.witnesses) == 20
    assert sum(item.kind == "negative" for item in corpus.witnesses) == 20
    assert all(item.machine_validated for item in corpus.witnesses)
    assert all(item.audit_result_digest for item in corpus.witnesses)
    assert all(step.pre and step.post for item in corpus.witnesses for step in item.steps)


def test_cactus_replay_audit_validates_all_expected_verdicts() -> None:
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
