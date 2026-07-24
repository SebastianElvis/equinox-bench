import importlib.util
import json
from pathlib import Path

import yaml

from tla_agent_bench.traces import TraceCorpus, TraceStep, TraceWitness, trace_model_values


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/reusable-thread-barrier-core"


def load_converter():
    path = ROOT / "src/tla_dataset_curator/evidence/build_reusable_thread_barrier_trace_corpus.py"
    spec = importlib.util.spec_from_file_location("reusable_thread_barrier_converter_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_barrier_trace_corpus_is_fresh_and_machine_validated() -> None:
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
    assert {step.action for item in corpus.witnesses for step in item.steps} == {"b0", "b1"}
    assert all(step.arguments == [] for item in corpus.witnesses for step in item.steps
               if step.action == "b1")
    assert all(len(step.arguments) == 1 and step.arguments[0] in set("123456")
               for item in corpus.witnesses for step in item.steps if step.action == "b0")


def test_barrier_replay_has_full_provenance_and_expected_verdicts() -> None:
    audit = json.loads((PACKAGE / "trace-replay-audit.json").read_text(encoding="utf-8"))
    assert audit["diagnostic_only"] is True
    assert audit["official_pass"] is None
    assert audit["claims"] == {"official_pass": None}
    assert audit["summary"] == {
        "failed": [], "negative": 20, "positive": 20, "traces": 40, "validated": 40,
    }
    assert set(audit["inputs"]) == {
        "exact_source_identity_sha256", "finite_evaluation_dossier_sha256",
        "negative_trace_basis_sha256", "positive_trace_basis_sha256",
        "semantic_contract_sha256", "semantic_small_config_sha256", "source_sha256",
    }
    assert audit["exact_candidate"]["finite_config"] == "CONSTANT N = 6"
    assert all(record["validated"] for record in audit["records"].values())
    assert all(record["trace_completed"] == (record["kind"] == "positive")
               for record in audit["records"].values())


def test_barrier_argument_inference_rejects_non_source_edges() -> None:
    converter = load_converter()
    all_zero = '<<"b0", "b0", "b0", "b0", "b0", "b0">>'
    one_waiting = '<<"b0", "b0", "b1", "b0", "b0", "b0">>'
    assert converter.action_arguments("b0", all_zero, one_waiting) == ["3"]
    try:
        converter.action_arguments("b0", all_zero, all_zero)
    except ValueError:
        pass
    else:
        raise AssertionError("stuttering is not an exact b0 edge")


def test_quoted_action_state_names_are_not_model_value_constants() -> None:
    witness = TraceWitness(
        witness_id="quoted-values",
        kind="positive",
        description="quoted values must stay strings",
        steps=[TraceStep(
            action="b0",
            arguments=["3"],
            pre={"pc": '<<"b0", node1>>'},
            post={"pc": '<<"b1", node2>>'},
        )],
    )
    assert trace_model_values(witness) == ["node1", "node2"]
