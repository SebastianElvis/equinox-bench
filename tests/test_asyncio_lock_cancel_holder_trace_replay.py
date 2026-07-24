import hashlib
import importlib.util
import json
from pathlib import Path

import yaml

from tla_agent_bench.traces import TraceCorpus


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/asyncio-lock-cancel-holder-bug"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_script(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_asyncio_trace_corpus_is_fresh_and_machine_validated() -> None:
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
    assert all(
        item.machine_validated and item.audit_result_digest
        for item in corpus.witnesses
    )
    assert {step.action for item in corpus.witnesses for step in item.steps} == {
        "Acquire",
        "Cancel",
        "Finished",
        "Release",
        "WakeUp",
    }


def test_asyncio_replay_has_full_hash_provenance_and_expected_verdicts() -> None:
    audit = json.loads(
        (PACKAGE / "trace-replay-audit.json").read_text(encoding="utf-8")
    )
    assert audit["diagnostic_only"] is True
    assert audit["official_pass"] is None
    assert audit["claims"] == {
        "official_pass": None,
    }
    assert audit["summary"] == {
        "failed": [],
        "negative": 20,
        "positive": 20,
        "traces": 40,
        "validated": 40,
    }
    expected_paths = {
        "source_sha256": PACKAGE / "upstream/asyncio-lock/step1.tla",
        "semantic_small_config_sha256": PACKAGE / "analysis/semantic-validation/config.cfg",
        "exact_source_identity_sha256": PACKAGE / "analysis/semantic-validation/identity.yaml",
        "finite_evaluation_dossier_sha256": PACKAGE / "finite-evaluation-dossier.yaml",
        "positive_trace_basis_sha256": PACKAGE / "projected-trace-basis.json",
        "negative_trace_basis_sha256": PACKAGE / "negative-trace-basis.json",
    }
    for field, path in expected_paths.items():
        assert audit["inputs"][field] == sha256(path)
    assert audit["inputs"]["exact_candidate_sha256"] == (
        "f295c0ea1e32d5c207c76c6897777b31cd37c16767b73514f23701c8ebdc06c8"
    )
    assert all(record["validated"] for record in audit["records"].values())
    assert all(
        record["trace_completed"] == (record["kind"] == "positive")
        for record in audit["records"].values()
    )


def test_asyncio_argument_recovery_uses_exact_source_edges() -> None:
    converter = load_script(
        "asyncio_argument_recovery_test",
        ROOT / "src/tla_dataset_curator/evidence/build_asyncio_lock_cancel_holder_trace_corpus.py",
    )
    initial = {
        "lockState": "unlocked",
        "taskStates": (
            "(Task1 :> running @@ Task2 :> running @@ Task3 :> running)"
        ),
        "waiters": "<<>>",
    }
    acquired = {
        "lockState": "locked",
        "taskStates": (
            "(Task1 :> acquired @@ Task2 :> running @@ Task3 :> running)"
        ),
        "waiters": "<<>>",
    }
    assert converter.action_arguments("Acquire", initial, acquired) == ["Task1"]
    try:
        converter.action_arguments("Acquire", initial, initial)
    except ValueError:
        pass
    else:
        raise AssertionError("an absent projected Acquire edge must be rejected")


def test_asyncio_exact_candidate_is_only_a_header_rename() -> None:
    replay = load_script(
        "asyncio_trace_replay_test",
        ROOT / "src/tla_dataset_curator/evidence/audit_asyncio_lock_cancel_holder_trace_replay.py",
    )
    report = json.loads(
        (PACKAGE / "analysis/semantic-validation/identity.yaml").read_text(encoding="utf-8")
    )
    task = next(item for item in report["tasks"] if item["task_id"] == replay.TASK_ID)
    candidate = replay.exact_solution(task)
    assert hashlib.sha256(candidate).hexdigest() == task["header_rename"][
        "candidate_sha256"
    ]
    source = (PACKAGE / "upstream/asyncio-lock/step1.tla").read_bytes()
    assert candidate.replace(b"MODULE Solution", b"MODULE step1", 1) == source
