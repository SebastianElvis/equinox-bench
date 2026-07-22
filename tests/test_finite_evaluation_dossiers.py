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
        "semantic_contract_tasks": 108,
        "generated_dossiers": 82,
        "by_status": {
            "ambiguous_passing_gold_evidence": 8,
            "generated_exact_dossier": 82,
            "missing_passing_gold_evidence": 12,
            "rejected_non_exact_evidence": 6,
        },
    }
    records = {item["task_id"]: item for item in audit["tasks"]}
    assert len(records) == 108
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
        "selected_gold_report": (
            "registry/declared-surface-upstream-small-multipaxos-timeout120-v1.json"
        ),
        "selection_basis": "unique_committed_registry_report",
    }
    assert records["abstract-thread-barrier"]["status"] == (
        "missing_passing_gold_evidence"
    )
    assert records["cactus-double-buffer"]["selection_basis"] == (
        "committed_task_local_identity"
    )
    assert records["aiorwlock-current-production"]["selection_basis"] == (
        "committed_dossier_pinned_history"
    )
    assert records["armonik-task-processing-1"]["selection_basis"] == (
        "committed_dossier_pinned_history"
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


def test_contract_comparison_canonicalizes_only_redundant_root_operator_paths() -> None:
    module = load_module()
    record = {
        "module_name": "MC",
        "constants": [],
        "variables": ["state"],
        "oracle_init_operator_path": ["Init"],
        "oracle_next_operator_path": ["Submodule", "Next"],
    }

    contract = module.expected_contract(record)
    without_redundant_init = dict(contract)
    without_redundant_init.pop("oracle_init_operator_path")

    assert module.canonical_contract(contract) == module.canonical_contract(
        without_redundant_init
    )
    assert module.canonical_contract(contract)["oracle_next_operator_path"] == [
        "Submodule",
        "Next",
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


def test_task_local_identity_has_precedence_over_duplicate_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = load_module()
    local = (
        "breadth-tasks/sample/exact-source-identity.json",
        {"tasks": [{"task_id": "sample"}]},
        {"task_id": "sample"},
        b"local",
    )
    history = [
        ("registry/old.json", {}, {"task_id": "sample"}, b"old"),
        ("registry/new.json", {}, {"task_id": "sample"}, b"new"),
    ]
    monkeypatch.setattr(
        module, "task_local_identity_candidate", lambda _task, _paths: local
    )
    monkeypatch.setattr(
        module,
        "existing_dossier_candidate",
        lambda *_args: pytest.fail("historical fallback must not run"),
    )

    selected, basis, available = module.select_gold_candidate(
        "sample", history, {local[0]}
    )

    assert selected is local
    assert basis == "committed_task_local_identity"
    assert available == [local[0], "registry/old.json", "registry/new.json"]


def test_existing_dossier_pin_resolves_history_by_path_and_hash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = load_module()
    selected = ("registry/selected.json", {}, {"task_id": "sample"}, b"exact")
    history = [
        ("registry/other.json", {}, {"task_id": "sample"}, b"other"),
        selected,
    ]
    dossier_path = "breadth-tasks/sample/finite-evaluation-dossier.yaml"
    dossier = {
        "task_id": "sample",
        "generation": {"mode": "mechanical_exact_gold_promotion_v1"},
        "evidence": {
            "gold_report": {
                "path": selected[0],
                "sha256": module.sha256(selected[3]),
            }
        },
    }
    monkeypatch.setattr(
        module,
        "git_blob",
        lambda path: yaml.safe_dump(dossier).encode() if path == dossier_path else b"",
    )

    assert module.existing_dossier_candidate(
        "sample", history, {dossier_path}
    ) is selected

    dossier["evidence"]["gold_report"]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="does not pin one valid historical"):
        module.existing_dossier_candidate("sample", history, {dossier_path})


def test_invalid_task_local_identity_does_not_fall_back_to_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = load_module()
    path = "breadth-tasks/sample/exact-source-identity.json"
    monkeypatch.setattr(
        module,
        "git_blob",
        lambda _path: json.dumps(
            {"tasks": [{"task_id": "other", "classification": "pass"}]}
        ).encode(),
    )

    with pytest.raises(ValueError, match="names another task"):
        module.select_gold_candidate(
            "sample",
            [("registry/fallback.json", {}, {"task_id": "sample"}, b"fallback")],
            {path},
        )


def test_existing_task_evidence_is_preserved_only_for_runtime_metadata(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = load_module()
    task_id = "sample"
    path = f"breadth-tasks/{task_id}/finite-evaluation-dossier.yaml"
    selected = (
        "registry/exact.json",
        {},
        {"task_id": task_id},
        b"report",
    )
    generated = {
        "task_id": task_id,
        "evidence": {
            "gold_report": {
                "path": selected[0],
                "sha256": module.sha256(selected[3]),
            }
        },
        "execution": {
            "docker_image": "new-image",
            "directions": {"forward": {"verdict": "pass", "duration_seconds": 1.0}},
        },
    }
    existing = json.loads(json.dumps(generated))
    existing["execution"]["docker_image"] = "old-image"
    existing["execution"]["directions"]["forward"]["duration_seconds"] = 2.0
    content = yaml.safe_dump(existing).encode()
    monkeypatch.setattr(module, "git_blob", lambda _path: content)

    assert module.preserved_existing_dossier(
        task_id, selected, generated, {path}
    ) == content

    existing["execution"]["directions"]["forward"]["verdict"] = "fail"
    content = yaml.safe_dump(existing).encode()
    assert module.preserved_existing_dossier(
        task_id, selected, generated, {path}
    ) is None
