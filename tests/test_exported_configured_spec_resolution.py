from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"

RESOLVED = {
    "phantom-read-copy-update-memory-safety",
    "snapshot-isolation-key-value-store",
    "lamport-fast-mutual-exclusion",
    "boulangerie-model-checker",
    "dfinity-governance-ledger",
    "dfinity-sns-governance-ledger",
    "ccf-abstract-consensus",
    "bosco-byzantine-consensus",
    "ringmaster-checkpoint-coordination",
    "crash-fault-folklore-broadcast",
    "lamport-clocked-mutual-exclusion",
    "nonblocking-atomic-commit",
    "nonblocking-atomic-commit-state-model",
    "dijkstra-scholten-termination-checker",
    "ewd687a-diffusing-termination",
    "ewd840-json-trace-export",
    "one-communication-step-consensus",
    "practical-smr-multipaxos",
    "write-through-cache-refinement",
}


def _module():
    spec = importlib.util.spec_from_file_location("exported_spec_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _probe(task_id: str) -> dict[str, object]:
    audit = yaml.safe_load(
        (ROOT / "registry/contract-scaffolding-audit.yaml").read_text()
    )
    record = next(item for item in audit["tasks"] if item["task_id"] == task_id)
    manifest_path = ROOT / record["manifest_path"]
    manifest = yaml.safe_load(manifest_path.read_text())
    config = next(
        item for item in manifest["local_files"] if item.get("role") == "config"
    )
    return {
        "task_id": task_id,
        "manifest_path": record["manifest_path"],
        "package_path": manifest_path.parent.relative_to(ROOT).as_posix(),
        "source_path": record["root"]["local_path"],
        "source_sha256": record["root"]["sha256"],
        "module_name": record["root"]["module_name"],
        "constants": record["declared_surface"]["constants"],
        "variables": record["declared_surface"]["variables"],
        "config_local_path": config["local_path"],
        "config_sha256": config["sha256"],
    }


def test_resolves_the_exact_recurrent_exported_spec_family() -> None:
    module = _module()
    next_overrides = {
        "nonblocking-atomic-commit": "progNNB",
        "nonblocking-atomic-commit-state-model": "progN",
    }
    for task_id in sorted(RESOLVED):
        aliases, evidence = module.infer_audited_configured_spec_aliases(
            _probe(task_id)
        )
        definition = evidence["specification_definition"]
        assert definition["mode"] == module.EXPORTED_CONFIGURED_SPEC_MODE
        assert definition["resolution"] == "transitive_unqualified_export"
        assert definition["source_path"].startswith("breadth-tasks/")
        assert len(definition["source_sha256"]) == 64
        assert definition["export_path"]
        assert aliases["oracle_init_operator_path"]
        assert aliases["oracle_next_operator_path"] == [
            next_overrides.get(task_id, "Next")
        ]
        for operator in evidence["operators"].values():
            assert operator["resolution"] == "reachable_unqualified_export"
            assert operator["export_path"]


def test_exported_spec_retry_recovers_the_transitive_state_vector() -> None:
    module = _module()
    expected = {
        "snapshot-isolation-key-value-store": [
            "store",
            "tx",
            "snapshotStore",
            "written",
            "missed",
        ],
        "lamport-fast-mutual-exclusion": [
            "clock",
            "req",
            "ack",
            "network",
            "crit",
        ],
    }
    for task_id, names in expected.items():
        evidence = module.infer_exported_state_variables(_probe(task_id))
        assert evidence["names"] == names
        assert evidence["mode"] == "source_dependency_closure_exported_state_v1"


def test_pluscal_same_module_redeclarations_are_one_state_symbol() -> None:
    module = _module()
    evidence = module.infer_exported_state_variables(
        _probe("phantom-read-copy-update-memory-safety")
    )
    assert evidence["names"] == [
        "Sections",
        "Threads",
        "Operations",
        "pc",
        "ThreadOperationId",
    ]
    duplicates = {
        item["name"]: item.get("duplicate_declaration_lines")
        for item in evidence["declarations"]
    }
    assert duplicates["Sections"] == [245]
    assert duplicates["Threads"] == [245]
    assert duplicates["Operations"] == [245]


def test_duplicate_variables_exported_from_multiple_modules_fail_closed(
    tmp_path: Path,
) -> None:
    module = _module()
    probe, root = _synthetic_probe(
        tmp_path,
        "EXTENDS A, B",
        {"A": "VARIABLE x", "B": "VARIABLE x"},
    )
    with pytest.raises(ValueError, match="ambiguous exported variable declarations: x"):
        module.infer_exported_state_variables(probe, root=root)


def _write_module(path: Path, name: str, body: str) -> str:
    text = f"---- MODULE {name} ----\n{body}\n====\n"
    path.write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode()).hexdigest()


def _synthetic_probe(
    tmp_path: Path,
    root_body: str,
    dependencies: dict[str, str],
) -> tuple[dict[str, object], Path]:
    package = tmp_path / "task"
    upstream = package / "upstream"
    upstream.mkdir(parents=True)
    root_hash = _write_module(upstream / "Root.tla", "Root", root_body)
    files = [
        {
            "role": "root",
            "local_path": "upstream/Root.tla",
            "sha256": root_hash,
        }
    ]
    for name, body in dependencies.items():
        digest = _write_module(upstream / f"{name}.tla", name, body)
        files.append(
            {
                "role": "dependency",
                "local_path": f"upstream/{name}.tla",
                "sha256": digest,
            }
        )
    config = "SPECIFICATION Spec\n"
    (upstream / "Root.cfg").write_text(config, encoding="utf-8")
    config_hash = hashlib.sha256(config.encode()).hexdigest()
    files.append(
        {
            "role": "config",
            "local_path": "upstream/Root.cfg",
            "sha256": config_hash,
        }
    )
    manifest = {"local_files": files}
    manifest_path = package / "breadth-task.yaml"
    manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
    return (
        {
            "task_id": "synthetic",
            "manifest_path": manifest_path.relative_to(tmp_path).as_posix(),
            "package_path": package.relative_to(tmp_path).as_posix(),
            "source_path": (upstream / "Root.tla")
            .relative_to(tmp_path)
            .as_posix(),
            "source_sha256": root_hash,
            "module_name": "Root",
            "config_local_path": "upstream/Root.cfg",
            "config_sha256": config_hash,
        },
        tmp_path,
    )


def test_rejects_ambiguous_exported_spec_definitions(tmp_path: Path) -> None:
    module = _module()
    probe, root = _synthetic_probe(
        tmp_path,
        "EXTENDS A, B",
        {
            "A": "Spec == Init /\\ [][Next]_x\nInit == TRUE\nNext == TRUE",
            "B": "Spec == Init /\\ [][Next]_x\nInit == TRUE\nNext == TRUE",
        },
    )
    with pytest.raises(ValueError, match="uniquely exported"):
        module.infer_audited_configured_spec_aliases(probe, root=root)


def test_named_instance_does_not_export_configured_spec(tmp_path: Path) -> None:
    module = _module()
    probe, root = _synthetic_probe(
        tmp_path,
        "dep == INSTANCE Dep",
        {
            "Dep": "Spec == Init /\\ [][Next]_x\nInit == TRUE\nNext == TRUE",
        },
    )
    with pytest.raises(ValueError, match="uniquely exported"):
        module.infer_audited_configured_spec_aliases(probe, root=root)


def test_unnamed_instance_substitutions_fail_closed(tmp_path: Path) -> None:
    module = _module()
    probe, root = _synthetic_probe(
        tmp_path,
        "CONSTANT C\nINSTANCE Dep WITH C <- 1",
        {
            "Dep": (
                "CONSTANT C\n"
                "Spec == Init /\\ [][Next]_x\nInit == TRUE\nNext == TRUE"
            ),
        },
    )
    with pytest.raises(ValueError, match="substitutions are unsupported"):
        module.infer_audited_configured_spec_aliases(probe, root=root)


def test_exported_spec_still_requires_canonical_decomposition(
    tmp_path: Path,
) -> None:
    module = _module()
    probe, root = _synthetic_probe(
        tmp_path,
        "EXTENDS Dep",
        {"Dep": "Spec == Init /\\ []Next\nInit == TRUE\nNext == TRUE"},
    )
    with pytest.raises(ValueError, match="canonical"):
        module.infer_audited_configured_spec_aliases(probe, root=root)


@pytest.mark.parametrize(
    ("task_id", "frozen_report"),
    [
        (
            "byzantine-paxos-consensus",
            "registry/declared-surface-gold-probe-smallest10-v3.json",
        ),
        (
            "bounded-blocking-queue",
            "registry/declared-surface-gold-probe-smallest10-v2.json",
        ),
    ],
)
def test_exact_config_setup_failure_is_a_neutral_diagnostic_record(
    task_id: str,
    frozen_report: str,
) -> None:
    module = _module()
    report = module.build_report(
        image="unused:test",
        timeout_seconds=60,
        probe_count=1,
        frozen_input=ROOT / frozen_report,
        frozen_task_ids=[task_id],
        audited_configured_spec_alias_retry=True,
        audited_exact_config_semantics=True,
    )
    module.validate_report(report)

    assert report["summary"]["by_classification"] == {
        "evaluator_infrastructure": 1
    }
    task = report["tasks"][0]
    assert task["classification"] == "evaluator_infrastructure"
    assert task["error_code"] == "exact_config_temporal_composition_unsupported"
    assert "canonical" in task["error"]
    assert task["semantic_pass"] is None
    assert task["semantic_equivalence_assessed"] is False
    assert task["official_pass"] is None
    assert task["directions"] == {}
    assert task["docker_returncode"] is None


def test_missing_specification_has_a_safe_setup_error() -> None:
    module = _module()
    code, message = module._safe_exact_config_setup_error(
        ValueError("config must contain exactly one SPECIFICATION directive")
    )
    assert code == "exact_config_specification_missing_or_ambiguous"
    assert message == (
        "The pinned TLC configuration does not contain exactly one usable "
        "SPECIFICATION directive."
    )


def test_late_exact_config_binding_failure_is_neutral(monkeypatch) -> None:
    module = _module()

    def fail_binding(*args, **kwargs):
        raise ValueError("root operator requires the nullary override retry: MISSING")

    monkeypatch.setattr(module, "infer_audited_config_bindings", fail_binding)
    report = module.build_report(
        image="unused:test",
        timeout_seconds=60,
        probe_count=1,
        frozen_input=ROOT / "registry/declared-surface-aiorwlock-exact-config-v1.json",
        frozen_task_ids=["aiorwlock-current-production"],
        audited_config_binding_retry=True,
        audited_configured_spec_alias_retry=True,
        audited_exact_config_semantics=True,
    )
    module.validate_report(report)

    task = report["tasks"][0]
    assert task["classification"] == "evaluator_infrastructure"
    assert task["error_code"] == "exact_config_setup_unsupported"
    assert task["semantic_pass"] is None
    assert task["official_pass"] is None


def test_exact_config_accepts_direct_init_next_directives() -> None:
    module = _module()
    report = json.loads(
        (
            ROOT
            / "registry/declared-surface-one-shot-primary-backup-replication-exact-config-v1.json"
        ).read_text(encoding="utf-8")
    )
    aliases, evidence = module.infer_audited_configured_spec_aliases(
        report["tasks"][0], include_configured_semantics=True
    )

    assert aliases["oracle_init_operator_path"] == ["Init"]
    assert aliases["oracle_next_operator_path"] == ["Next"]
    assert evidence["config"]["behavior_mode"] == "init_next"
    assert evidence["specification_definition"]["mode"] == (
        "configured_init_next_directives"
    )
