from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"


def probe_module():
    spec = importlib.util.spec_from_file_location("sany_export_preflight", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _preflight_fixture(tmp_path: Path, root_body: str) -> dict:
    module = probe_module()
    package = tmp_path / "breadth-tasks/example"
    upstream = package / "upstream"
    upstream.mkdir(parents=True)
    base = (
        b"---- MODULE Base ----\n"
        + (
            b"VARIABLE state\nInit == state = 0\nNext == state' = state\n"
            if root_body.startswith("EXTENDS")
            else b"Init == TRUE\nNext == TRUE\n"
        )
        + b"====\n"
    )
    root = (
        "---- MODULE Root ----\n" + root_body.rstrip() + "\n====\n"
    ).encode()
    (upstream / "Base.tla").write_bytes(base)
    (upstream / "Root.tla").write_bytes(root)
    manifest = {
        "local_files": [
            {
                "role": "dependency",
                "local_path": "upstream/Base.tla",
                "sha256": module.sha256(base),
            },
            {
                "role": "root",
                "local_path": "upstream/Root.tla",
                "sha256": module.sha256(root),
            },
        ]
    }
    manifest_path = package / "breadth-task.yaml"
    manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
    return {
        "task_id": "example",
        "manifest_path": "breadth-tasks/example/breadth-task.yaml",
        "package_path": "breadth-tasks/example",
        "source_path": "breadth-tasks/example/upstream/Root.tla",
        "source_sha256": module.sha256(root),
        "module_name": "Root",
    }


@pytest.mark.parametrize("root_body", ["EXTENDS Base", "INSTANCE Base"])
def test_pinned_sany_verifies_transitively_exported_init_next(
    tmp_path: Path,
    root_body: str,
) -> None:
    module = probe_module()
    probe = _preflight_fixture(tmp_path, root_body)

    evidence = module.infer_sany_exported_init_next(
        probe,
        root=tmp_path,
        jar_path=ROOT / "tools/tla2tools.jar",
    )

    assert evidence["mode"] == module.SANY_OPERATOR_EXPORT_MODE
    assert evidence["passed"] is True
    assert evidence["root"] == {
        "module": "Root",
        "source_path": "breadth-tasks/example/upstream/Root.tla",
        "source_sha256": probe["source_sha256"],
    }
    assert evidence["operators"] == {
        "init": {
            "name": "Init",
            "preflight_reference": "Init",
            "export_alias": "ExportedInit",
        },
        "next": {
            "name": "Next",
            "preflight_reference": "Next",
            "export_alias": "ExportedNext",
        },
    }
    if root_body.startswith("EXTENDS"):
        assert evidence["state_variables"]["names"] == ["state"]
        declaration = evidence["state_variables"]["declarations"][0]
        assert declaration["declaration_module"] == "Base"
        assert declaration["declaration_path"] == (
            "breadth-tasks/example/upstream/Base.tla"
        )
        assert declaration["declaration_sha256"] == module.sha256(
            (tmp_path / declaration["declaration_path"]).read_bytes()
        )
        assert declaration["declaration_line"] == 2
        assert declaration["declaration_text"] == "VARIABLE state"
        assert declaration["export_path"] == [
            {"from": "Root", "kind": "EXTENDS", "to": "Base"}
        ]
    else:
        assert evidence["state_variables"] == {
            "mode": "source_dependency_closure_exported_state_v1",
            "names": [],
            "declarations": [],
        }
    assert [item["module"] for item in evidence["module_closure"]] == [
        "Base",
        "Root",
    ]
    assert evidence["result"]["exit_code"] == 0
    assert evidence["result"]["timed_out"] is False


def test_named_instance_does_not_claim_unqualified_exports(tmp_path: Path) -> None:
    module = probe_module()
    probe = _preflight_fixture(tmp_path, "Nested == INSTANCE Base")

    with pytest.raises(ValueError, match="did not verify exported Init/Next"):
        module.infer_sany_exported_init_next(
            probe,
            root=tmp_path,
            jar_path=ROOT / "tools/tla2tools.jar",
        )


def test_pinned_sany_uses_exact_configured_init_next_names(tmp_path: Path) -> None:
    module = probe_module()
    probe = _preflight_fixture(
        tmp_path,
        "EXTENDS Base\nHInit == Init\nHNext == Next",
    )
    config = b"INIT HInit\nNEXT HNext\n"
    config_path = tmp_path / probe["package_path"] / "upstream/Root.cfg"
    config_path.write_bytes(config)
    probe.update(
        {
            "config_local_path": "upstream/Root.cfg",
            "config_sha256": module.sha256(config),
        }
    )

    evidence = module.infer_sany_exported_init_next(
        probe,
        root=tmp_path,
        jar_path=ROOT / "tools/tla2tools.jar",
    )

    assert evidence["passed"] is True
    assert evidence["operators"] == {
        "init": {
            "name": "HInit",
            "preflight_reference": "HInit",
            "export_alias": "ExportedInit",
        },
        "next": {
            "name": "HNext",
            "preflight_reference": "HNext",
            "export_alias": "ExportedNext",
        },
    }
    assert evidence["configuration"] == {
        "mode": "exact_imported_config_init_next_v1",
        "local_path": "upstream/Root.cfg",
        "sha256": module.sha256(config),
        "directives": {
            "init": {
                "directive": "INIT",
                "operator": "HInit",
                "line": 1,
                "text": "INIT HInit",
            },
            "next": {
                "directive": "NEXT",
                "operator": "HNext",
                "line": 2,
                "text": "NEXT HNext",
            },
        },
    }


def test_configured_operator_export_fails_closed_on_duplicate_directive(
    tmp_path: Path,
) -> None:
    module = probe_module()
    probe = _preflight_fixture(tmp_path, "EXTENDS Base")
    config = b"INIT Init\nINIT OtherInit\nNEXT Next\n"
    config_path = tmp_path / probe["package_path"] / "upstream/Root.cfg"
    config_path.write_bytes(config)
    probe.update(
        {
            "config_local_path": "upstream/Root.cfg",
            "config_sha256": module.sha256(config),
        }
    )

    with pytest.raises(ValueError, match="exactly one INIT and NEXT"):
        module.infer_sany_exported_init_next(
            probe,
            root=tmp_path,
            jar_path=ROOT / "tools/tla2tools.jar",
        )


def test_outer_module_text_preserves_nested_module_until_outer_end() -> None:
    module = probe_module()
    source = """---- MODULE Outer ----
VARIABLE outerState
---- MODULE Inner ----
VARIABLE innerState
====
Exported == INSTANCE Inner
====
archival prose
"""

    outer = module._outer_module_text(source)

    assert "Exported == INSTANCE Inner" in outer
    assert "archival prose" not in outer
    assert module._root_variable_declarations(outer) == {
        "outerState": {
            "line": 2,
            "text": "VARIABLE outerState",
        }
    }


def _selection_fixture(tmp_path: Path) -> Path:
    module = probe_module()
    tasks = []
    for rank in range(1, 20):
        task_id = f"task-{rank:02d}"
        package = tmp_path / "breadth-tasks" / task_id
        upstream = package / "upstream"
        upstream.mkdir(parents=True)
        module_name = f"Root{rank}"
        padding = " " * rank
        source = (
            f"---- MODULE {module_name} ----\nEXTENDS Naturals\n"
            f"Value == {rank}{padding}\n====\n"
        ).encode()
        config = b"CONSTANT N = 1\n"
        source_path = upstream / f"{module_name}.tla"
        config_path = upstream / f"{module_name}.cfg"
        source_path.write_bytes(source)
        config_path.write_bytes(config)
        manifest = {
            "local_files": [
                {
                    "role": "root",
                    "local_path": f"upstream/{module_name}.tla",
                    "upstream_path": f"{module_name}.tla",
                    "sha256": module.sha256(source),
                },
                {
                    "role": "config",
                    "local_path": f"upstream/{module_name}.cfg",
                    "upstream_path": f"{module_name}.cfg",
                    "sha256": module.sha256(config),
                },
            ]
        }
        manifest_path = package / "breadth-task.yaml"
        manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
        tasks.append(
            {
                "task_id": task_id,
                "domain": "distributed",
                "manifest_path": manifest_path.relative_to(tmp_path).as_posix(),
                "classification": module.CLASSIFICATION,
                "parser": {"supported": True, "issues": []},
                "semantic_contract_evidence": {"present": False},
                "root": {
                    "local_path": source_path.relative_to(tmp_path).as_posix(),
                    "sha256": module.sha256(source),
                    "module_name": module_name,
                },
                "declared_surface": {"constants": [], "variables": ["state"]},
            }
        )
    audit_path = tmp_path / "registry/audit.yaml"
    audit_path.parent.mkdir()
    audit_path.write_text(yaml.safe_dump({"tasks": tasks}), encoding="utf-8")
    return audit_path


def test_selector_keeps_default_fail_closed_and_bounds_preflight_to_rank_18(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = probe_module()
    audit = _selection_fixture(tmp_path)
    calls: list[int] = []

    def fake_preflight(probe: dict, **_: object) -> dict:
        rank = int(probe["task_id"].split("-")[-1])
        calls.append(rank)
        return {
            "mode": module.SANY_OPERATOR_EXPORT_MODE,
            "passed": True,
            "root": {},
            "operators": {
                "init": {"name": "Init"},
                "next": {"name": "Next"},
            },
        }

    monkeypatch.setattr(module, "infer_sany_exported_init_next", fake_preflight)

    probes, excluded = module.select_probes(
        root=tmp_path,
        audit_path=audit,
        count=10,
    )
    assert probes == []
    assert len(excluded) == 19
    assert calls == []

    probes, excluded = module.select_probes(
        root=tmp_path,
        audit_path=audit,
        count=10,
        sany_operator_export_preflight=True,
        operator_export_rank_limit=18,
    )
    assert [probe["operator_export_candidate_rank"] for probe in probes] == list(
        range(1, 11)
    )
    assert calls == list(range(1, 19))
    rank_19 = next(
        item for item in excluded if item["operator_export_candidate_rank"] == 19
    )
    assert rank_19["reason"] == "init_next_not_verified"


def test_broad_surface_selector_is_explicit_and_fail_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = probe_module()
    audit_path = _selection_fixture(tmp_path)
    audit = yaml.safe_load(audit_path.read_text(encoding="utf-8"))
    by_id = {task["task_id"]: task for task in audit["tasks"]}
    by_id["task-01"]["classification"] = "partial_declared_surface_mentions"
    by_id["task-02"]["classification"] = "unsupported_parser_case"
    by_id["task-02"]["parser"] = {
        "supported": False,
        "issues": ["fixture parser failure"],
    }
    by_id["task-03"]["classification"] = "no_declared_surface_mentions"
    no_config_manifest = tmp_path / by_id["task-03"]["manifest_path"]
    manifest = yaml.safe_load(no_config_manifest.read_text(encoding="utf-8"))
    manifest["local_files"] = [
        item for item in manifest["local_files"] if item["role"] != "config"
    ]
    no_config_manifest.write_text(yaml.safe_dump(manifest), encoding="utf-8")
    audit_path.write_text(yaml.safe_dump(audit), encoding="utf-8")

    calls: list[str] = []

    def fake_preflight(candidate: dict, **_: object) -> dict:
        calls.append(candidate["task_id"])
        return {
            "mode": module.SANY_OPERATOR_EXPORT_MODE,
            "passed": True,
            "root": {},
            "operators": {
                "init": {"name": "Init"},
                "next": {"name": "Next"},
            },
        }

    monkeypatch.setattr(module, "infer_sany_exported_init_next", fake_preflight)

    with pytest.raises(ValueError, match="require SANY operator-export"):
        module.select_probes(
            root=tmp_path,
            audit_path=audit_path,
            count=1,
            all_parser_supported_surfaces=True,
        )

    default, _ = module.select_probes(
        root=tmp_path,
        audit_path=audit_path,
        count=19,
        sany_operator_export_preflight=True,
        operator_export_rank_limit=30,
    )
    assert "task-01" not in {task["task_id"] for task in default}

    calls.clear()
    expanded, excluded = module.select_probes(
        root=tmp_path,
        audit_path=audit_path,
        count=19,
        sany_operator_export_preflight=True,
        all_parser_supported_surfaces=True,
        operator_export_rank_limit=30,
    )
    selected_ids = {task["task_id"] for task in expanded}
    assert "task-01" in selected_ids
    assert "task-02" not in selected_ids
    assert "task-03" not in selected_ids
    assert "task-02" not in calls
    assert "task-03" not in calls
    no_config = next(item for item in excluded if item["task_id"] == "task-03")
    assert no_config["reason"] == "no_imported_config"
    partial = next(task for task in expanded if task["task_id"] == "task-01")
    assert partial["init_next_operator_evidence"]["mode"] == (
        module.SANY_OPERATOR_EXPORT_MODE
    )
    assert partial["surface_audit_evidence"] == {
        "mode": module.ALL_PARSER_SUPPORTED_SURFACES_MODE,
        "classification": "partial_declared_surface_mentions",
        "parser": {"supported": True, "issues": []},
        "semantic_contract_present": False,
    }

    report = {
        "execution": {
            "all_parser_supported_surfaces": True,
            "sany_operator_export_preflight": True,
        },
        "selection": {
            "audit_path": audit_path.relative_to(tmp_path).as_posix(),
            "classification": None,
            "surface_selection_policy": (
                module.ALL_PARSER_SUPPORTED_SURFACES_MODE
            ),
        },
        "tasks": [partial],
    }
    module._validate_surface_selection_evidence(report, root=tmp_path)
    partial["surface_audit_evidence"]["classification"] = (
        "no_declared_surface_mentions"
    )
    with pytest.raises(ValueError, match="surface audit evidence drift"):
        module._validate_surface_selection_evidence(report, root=tmp_path)


def test_broad_surface_cli_requires_explicit_sany_mode() -> None:
    process = subprocess.run(
        [sys.executable, str(SCRIPT), "--all-parser-supported-surfaces"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    assert process.returncode == 2
    assert (
        "--all-parser-supported-surfaces requires "
        "--sany-operator-export-preflight"
    ) in process.stderr


def test_frozen_retry_preserves_operator_export_attestation(tmp_path: Path) -> None:
    module = probe_module()
    task = {
        "task_id": "example",
        "domain": "distributed",
        "manifest_path": "breadth-tasks/example/breadth-task.yaml",
        "package_path": "breadth-tasks/example",
        "source_path": "breadth-tasks/example/upstream/Root.tla",
        "source_bytes": 10,
        "source_sha256": "0" * 64,
        "module_name": "Root",
        "constants": [],
        "variables": ["state"],
        "config_local_path": "upstream/Root.cfg",
        "config_upstream_path": "Root.cfg",
        "config_sha256": "1" * 64,
        "init_next_operator_evidence": {"mode": module.SANY_OPERATOR_EXPORT_MODE},
        "operator_export_candidate_rank": 7,
    }
    report = tmp_path / "frozen.json"
    report.write_text(json.dumps({"tasks": [task]}), encoding="utf-8")

    assert module.frozen_probe_inputs(report) == [task]


def test_first_export_batch_recovers_four_inherited_state_vectors() -> None:
    module = probe_module()
    report = json.loads(
        (ROOT / "registry/declared-surface-sany-export-first10-v1.json")
        .read_text(encoding="utf-8")
    )
    expected = {
        "lamport-bakery-model-checker": [
            "num", "flag", "pc", "unchecked", "max", "nxt"
        ],
        "lamport-fast-mutual-exclusion": [
            "clock", "req", "ack", "network", "crit"
        ],
        "boulangerie-model-checker": [
            "num", "flag", "pc", "unchecked", "max", "nxt", "previous"
        ],
        "ringmaster-checkpoint-coordination": [
            "IsNodeUp",
            "NetworkPath",
            "Leader",
            "ReplicatedLog",
            "ExecutionCounter",
            "LastVotePayload",
            "CurrentLease",
            "CanTakeCheckpoint",
            "IsTakingCheckpoint",
            "TimeoutCounter",
            "LatestCheckpoint",
        ],
    }
    records = {task["task_id"]: task for task in report["tasks"]}
    for task_id, names in expected.items():
        evidence = module.infer_exported_state_variables(records[task_id])
        assert evidence["names"] == names
        assert all(item["export_path"] for item in evidence["declarations"])
        assert all(
            len(item["declaration_sha256"]) == 64
            for item in evidence["declarations"]
        )


def test_first_export_batch_composes_audited_config_bindings() -> None:
    module = probe_module()
    report = ROOT / "registry/declared-surface-sany-export-first10-v1.json"
    expected = {
        "lamport-bakery-model-checker": {
            "constants": ["MaxNat", "N"],
            "scope": {"NatOverride": "0 .. MaxNat"},
            "overrides": {},
            "substitutions": {"Nat": "NatOverride"},
        },
        "lamport-fast-mutual-exclusion": {
            "constants": ["MaxNat", "N", "maxClock"],
            "scope": {"NatOverride": "0 .. MaxNat"},
            "overrides": {},
            "substitutions": {"Nat": "NatOverride"},
        },
        "boulangerie-model-checker": {
            "constants": ["MaxNat", "N"],
            "scope": {"NatOverride": "0 .. MaxNat"},
            "overrides": {},
            "substitutions": {"Nat": "NatOverride"},
        },
        "ringmaster-checkpoint-coordination": {
            "constants": ["MaxLog", "MaxNat", "Majority", "Node"],
            "scope": {"MCLogIndex": "1..MaxLog", "MCNat": "0..MaxNat"},
            "overrides": {
                "NoCheckpointLease": "NoCheckpointLease",
                "NoNode": "NoNode",
            },
            "substitutions": {
                "LogIndex": "MCLogIndex",
                "Nat": "MCNat",
            },
        },
    }
    for task_id, wanted in expected.items():
        probe = module.frozen_probe_inputs(report, [task_id])[0]
        bindings, evidence = module.infer_audited_config_bindings(probe)
        assert bindings["constants"] == wanted["constants"]
        assert bindings["config_scope_operators"] == wanted["scope"]
        assert bindings["nullary_operator_overrides"] == wanted["overrides"]
        assert (
            bindings["exported_operator_substitutions"]
            == wanted["substitutions"]
        )
        assert evidence["reachable_extends_modules"]
        assert all(
            item["source_path"].startswith(f"breadth-tasks/{task_id}/")
            for item in evidence["reachable_extends_modules"]
        )
        contract = module.semantic_contract({**probe, **bindings})
        assert contract["variables"] == probe["variables"]
        assert contract["config_scope_operators"] == wanted["scope"]
        assert (
            contract["exported_operator_substitutions"]
            == wanted["substitutions"]
        )
        if wanted["overrides"]:
            assert contract["nullary_operator_overrides"] == wanted["overrides"]
