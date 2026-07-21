from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/build_finite_evaluation_dossiers.py"
AUDIT = ROOT / "registry/finite-evaluation-dossier-audit-v1.yaml"


def load_module():
    spec = importlib.util.spec_from_file_location("finite_dossiers", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_generated_dossiers_are_deterministic() -> None:
    subprocess.run(
        ["uv", "run", "python", str(SCRIPT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_no_obsolete_generated_dossier_survives_the_exact_set() -> None:
    module = load_module()
    expected = {
        path
        for path in module.rendered_outputs()
        if path.endswith("/finite-evaluation-dossier.yaml")
    }
    assert module.committed_generated_dossiers() == expected


def test_audit_is_complete_and_fail_closed() -> None:
    audit = yaml.safe_load(AUDIT.read_text(encoding="utf-8"))
    assert audit["summary"] == {
        "semantic_contract_tasks": 67,
        "generated_dossiers": 57,
        "by_status": {
            "generated_exact_dossier": 57,
            "missing_passing_gold_evidence": 9,
            "rejected_non_exact_evidence": 1,
        },
    }
    records = {item["task_id"]: item for item in audit["tasks"]}
    assert len(records) == 67
    assert records["practical-smr-multipaxos"] == {
        "task_id": "practical-smr-multipaxos",
        "status": "rejected_non_exact_evidence",
        "detail": (
            "practical-smr-multipaxos: semantic-small.cfg is not the exact "
            "promoted scope"
        ),
        "gold_reports": [
            "registry/declared-surface-upstream-small-multipaxos-timeout120-v1.json"
        ],
    }
    assert records["abstract-thread-barrier"]["status"] == (
        "missing_passing_gold_evidence"
    )


def test_expected_contract_preserves_required_standard_module_closure() -> None:
    module = load_module()
    record = {
        "module_name": "MC",
        "constants": [],
        "variables": ["state"],
        "config_scope_extends": ["FiniteSets", "Sequences"],
    }
    assert module.expected_contract(record)["config_scope_extends"] == [
        "FiniteSets",
        "Sequences",
    ]


def test_every_generated_dossier_pins_exhaustive_bidirectional_evidence() -> None:
    audit = yaml.safe_load(AUDIT.read_text(encoding="utf-8"))
    eligible = {
        item["task_id"]
        for item in audit["tasks"]
        if item["status"] == "generated_exact_dossier"
    }
    generated = set()
    for path in sorted(ROOT.glob("breadth-tasks/*/finite-evaluation-dossier.yaml")):
        dossier = yaml.safe_load(path.read_text(encoding="utf-8"))
        if dossier.get("schema_version") != "1.0":
            continue
        if dossier.get("generation", {}).get("mode") != (
            "mechanical_exact_gold_promotion_v1"
        ):
            continue
        task_id = dossier["task_id"]
        generated.add(task_id)
        assert dossier["claims"] == {
            "bounded_bidirectional_equivalence": True,
            "unbounded_equivalence": False,
            "official_benchmark_pass": None,
        }
        assert dossier["execution"]["network"] == "none"
        assert dossier["execution"]["sequential"] is True
        assert dossier["execution"]["reported_limits"][
            "timeout_seconds_per_direction"
        ] >= 1
        assert set(dossier["execution"]["directions"]) == {
            "oracle_behavior_in_candidate",
            "candidate_behavior_in_oracle",
        }
        for direction in dossier["execution"]["directions"].values():
            assert direction["verdict"] == "pass"
            assert direction["exhaustive"] is True
            assert direction["states_generated"] >= 1
            assert direction["distinct_states"] >= 1
            assert direction["depth"] >= 0
            assert direction["duration_seconds"] >= 0

        evidence = dossier["evidence"]
        report = json.loads((ROOT / evidence["gold_report"]["path"]).read_text())
        assert report["probe_version"] == evidence["gold_report"]["probe_version"]
        assert len(dossier["upstream"]["commit"]) >= 40
        assert dossier["upstream"]["artifact_files"]

    assert generated == eligible


def test_direction_validation_rejects_non_exhaustive_or_partial_records() -> None:
    module = load_module()
    valid = {
        "verdict": "pass",
        "states_generated": 10,
        "distinct_states": 4,
        "depth": 3,
        "duration_seconds": 0.25,
    }
    assert module.validate_direction("task", "direction", valid)["exhaustive"] is True
    with pytest.raises(ValueError, match="did not exhaust"):
        module.validate_direction("task", "direction", {**valid, "verdict": "timeout"})
    with pytest.raises(ValueError, match="invalid distinct_states"):
        module.validate_direction("task", "direction", {**valid, "distinct_states": None})


def test_manifest_hash_validation_rejects_drift(monkeypatch: pytest.MonkeyPatch) -> None:
    module = load_module()
    monkeypatch.setattr(module, "git_blob", lambda _path: b"actual")
    with pytest.raises(ValueError, match="manifest hash differs"):
        module.validate_artifact_file(
            "task",
            "breadth-tasks/task",
            {
                "role": "root",
                "local_path": "upstream/Root.tla",
                "upstream_path": "Root.tla",
                "sha256": "0" * 64,
            },
            {"breadth-tasks/task/upstream/Root.tla"},
        )
