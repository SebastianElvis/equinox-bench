import importlib.util
import json
from pathlib import Path

import pytest
import yaml

from tla_agent_bench.traces import TraceCorpus


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "kayadb-wal-crash-recovery"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
IDENTITY = ROOT / "registry/declared-surface-kayadb-wal-crash-recovery-exact-config-v1.json"


def load_script(name: str):
    path = ROOT / "scripts" / name
    spec = importlib.util.spec_from_file_location(f"{path.stem}_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_kayadb_trace_corpus_is_fresh_and_machine_validated() -> None:
    converter = load_script("build_exact_nullary_trace_corpus.py")
    assert (PACKAGE / "trace-corpus.yaml").read_bytes() == converter.rendered(
        TASK_ID, include_audit=True
    )
    corpus = TraceCorpus.model_validate(
        yaml.safe_load((PACKAGE / "trace-corpus.yaml").read_text(encoding="utf-8"))
    )
    assert len(corpus.witnesses) == 40
    assert sum(item.kind == "positive" for item in corpus.witnesses) == 20
    assert sum(item.kind == "negative" for item in corpus.witnesses) == 20
    assert all(item.machine_validated and item.audit_result_digest for item in corpus.witnesses)
    assert {step.action for item in corpus.witnesses for step in item.steps} == {
        "AppendVolatile", "CrashRecover", "FsyncAndAck",
    }
    assert all(step.arguments == [] for item in corpus.witnesses for step in item.steps)
    assert all(
        set(step.pre) == {"acked", "log", "phase", "recovered", "stableLen"}
        and set(step.post) == set(step.pre)
        for item in corpus.witnesses
        for step in item.steps
    )


def test_kayadb_replay_has_full_provenance_and_expected_verdicts() -> None:
    audit = json.loads((PACKAGE / "trace-replay-audit.json").read_text(encoding="utf-8"))
    assert audit["diagnostic_only"] is True
    assert audit["official_pass"] is None
    assert audit["claims"] == {"calibration_acceptance": None, "official_pass": None}
    assert audit["summary"] == {
        "failed": [], "negative": 20, "positive": 20, "traces": 40, "validated": 40,
    }
    assert set(audit["inputs"]) == {
        "basis_toolchain", "exact_source_identity", "finite_evaluation_dossier_sha256",
        "negative_trace_basis_sha256", "positive_trace_basis_sha256",
        "semantic_contract_sha256", "semantic_small_config_sha256", "source", "source_modules",
    }
    assert audit["exact_candidate"] == {
        "header_byte_start": 12,
        "module": "Solution",
        "sha256": "ccfe084abc29ef3db076a533723b3631d647f7aa9f2244f448e62b899f3294fb",
        "source_module": "WalCrash",
        "transformation": "unique reversible module-header rename only",
    }
    assert audit["execution"]["docker_image_id"].startswith("sha256:")
    assert audit["execution"]["network"] == "none"
    assert audit["execution"]["cpus"] == 8
    assert audit["execution"]["memory_gib"] == 16
    assert all(record["validated"] and not record["timed_out"]
               for record in audit["records"].values())
    assert all(record["trace_completed"] == (record["kind"] == "positive")
               for record in audit["records"].values())


def test_exact_candidate_is_the_pinned_header_only_identity() -> None:
    replay = load_script("audit_exact_nullary_trace_replay.py")
    task, source, candidate = replay.exact_identity(TASK_ID, IDENTITY)
    assert replay.sha256(source) == task["source_sha256"]
    assert replay.sha256_bytes(candidate) == task["header_rename"]["candidate_sha256"]
    assert candidate.count(b"MODULE Solution") == 1
    assert len(candidate) == source.stat().st_size


def test_nullary_converter_rejects_parameterized_source_actions(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    converter = load_script("build_exact_nullary_trace_corpus.py")
    original_paths = converter.paths(TASK_ID)
    action = json.loads(original_paths["action"].read_text(encoding="utf-8"))
    action["source_actions"][0]["arity"] = 1
    bad_action = tmp_path / "action-reachability.json"
    bad_action.write_text(json.dumps(action), encoding="utf-8")
    monkeypatch.setattr(
        converter,
        "paths",
        lambda task_id: {**original_paths, "action": bad_action},
    )
    with pytest.raises(ValueError, match="does not accept parameterized actions"):
        converter.graph_parts(TASK_ID)
