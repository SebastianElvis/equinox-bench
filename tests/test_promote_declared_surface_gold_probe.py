from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/promote_declared_surface_gold_probe.py"


def _module():
    spec = importlib.util.spec_from_file_location(
        "promote_declared_surface_gold_probe", SCRIPT
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def test_render_contract_preserves_audited_config_model_values() -> None:
    module = _module()
    contract = module.ObservableSemanticContract(
        oracle_module="Protocol",
        candidate_module="Solution",
        constants=["Node"],
        variables=["state"],
        config_model_values={"n1": "n1"},
    )
    rendered = yaml.safe_load(module._render_contract(contract))
    assert rendered["config_model_values"] == {"n1": "n1"}


def test_render_contract_preserves_module_scoped_operator_overrides() -> None:
    module = _module()
    contract = module.ObservableSemanticContract(
        oracle_module="Protocol",
        candidate_module="Solution",
        constants=["Node"],
        variables=["state"],
        module_scoped_operator_overrides={
            "Epochs": {
                "module": "ProtocolCore",
                "expression": "{0, 1, 2}",
            }
        },
    )
    rendered = yaml.safe_load(module._render_contract(contract))
    assert rendered["module_scoped_operator_overrides"] == {
        "Epochs": {
            "module": "ProtocolCore",
            "expression": "{0, 1, 2}",
        }
    }


def test_render_contract_preserves_parameterized_constant_signatures() -> None:
    module = _module()
    contract = module.ObservableSemanticContract(
        oracle_module="Protocol",
        candidate_module="Solution",
        constants=["Node", "Lookup"],
        parameterized_constant_arities={"Lookup": 1},
        variables=["state"],
    )
    rendered = yaml.safe_load(module._render_contract(contract))
    assert rendered["parameterized_constant_arities"] == {"Lookup": 1}


def test_render_contract_preserves_parameterized_config_environment() -> None:
    module = _module()
    contract = module.ObservableSemanticContract(
        oracle_module="Protocol",
        candidate_module="Solution",
        constants=["Lookup"],
        parameterized_constant_arities={"Lookup": 1},
        variables=["state"],
        config_scope_operators={"FiniteLookup": "item"},
        config_scope_operator_parameters={"FiniteLookup": ["item"]},
    )
    rendered = yaml.safe_load(module._render_contract(contract))
    assert rendered["config_scope_operator_parameters"] == {
        "FiniteLookup": ["item"]
    }


def test_render_contract_preserves_exported_operator_substitutions() -> None:
    module = _module()
    contract = module.ObservableSemanticContract(
        oracle_module="Protocol",
        candidate_module="Solution",
        variables=["state"],
        config_scope_operators={"MCNat": "0 .. 3"},
        exported_operator_substitutions={"Nat": "MCNat"},
    )
    rendered = yaml.safe_load(module._render_contract(contract))
    assert rendered["exported_operator_substitutions"] == {"Nat": "MCNat"}


def test_render_contract_keeps_constraints_oracle_only() -> None:
    module = _module()
    contract = module.ObservableSemanticContract(
        oracle_module="Protocol",
        variables=["state"],
        oracle_state_constraints=["Bounded"],
        oracle_action_constraints=["AllowedStep"],
    )

    rendered = yaml.safe_load(module._render_contract(contract))

    assert rendered["oracle_state_constraints"] == ["Bounded"]
    assert rendered["oracle_action_constraints"] == ["AllowedStep"]
    assert "candidate_state_constraints" not in rendered
    assert "candidate_action_constraints" not in rendered


def test_render_contract_preserves_exported_constant_substitutions() -> None:
    module = _module()
    contract = module.ObservableSemanticContract(
        oracle_module="Protocol",
        constants=[],
        variables=["state"],
        config_scope_operators={"Neighbors": "{<<1, 2>>}"},
        exported_constant_substitutions={"nbrs": "Neighbors"},
    )
    rendered = yaml.safe_load(module._render_contract(contract))
    assert rendered["exported_constant_substitutions"] == {
        "nbrs": "Neighbors"
    }


def test_render_contract_preserves_scope_extends() -> None:
    module = _module()
    contract = module.ObservableSemanticContract(
        oracle_module="Protocol",
        variables=["state"],
        config_scope_extends=["FiniteSets"],
        config_scope_operators={"Count": "Cardinality({1})"},
    )

    rendered = yaml.safe_load(module._render_contract(contract))

    assert rendered["config_scope_extends"] == ["FiniteSets"]


def test_render_contract_preserves_exported_scope_operators() -> None:
    module = _module()
    contract = module.ObservableSemanticContract(
        oracle_module="Protocol",
        constants=["Network"],
        variables=["state"],
        config_scope_extends=["NetworkModel"],
        config_scope_exported_operators=["SmallNetwork"],
        config_scope_substitutions={"Network": "SmallNetwork"},
    )

    rendered = yaml.safe_load(module._render_contract(contract))

    assert rendered["config_scope_exported_operators"] == ["SmallNetwork"]


def test_render_contract_preserves_config_rhs_scope_and_model_values() -> None:
    module = _module()
    contract = module.ObservableSemanticContract(
        oracle_module="Protocol",
        candidate_module="Solution",
        constants=["Offers", "Root"],
        variables=["state"],
        config_scope_operators={"OffersVal": "{{a}, {b}}"},
        config_scope_substitutions={"Offers": "OffersVal"},
        config_model_value_substitutions={"Root": "RootVal"},
    )
    rendered = yaml.safe_load(module._render_contract(contract))

    assert rendered["config_scope_substitutions"] == {
        "Offers": "OffersVal"
    }
    assert rendered["config_model_value_substitutions"] == {
        "Root": "RootVal"
    }


def test_real_transitive_config_binding_pass_validates_for_promotion() -> None:
    module = _module()
    report = json.loads(
        (
            ROOT
            / "registry/declared-surface-sany-export-binding-retry-v2.json"
        ).read_text(encoding="utf-8")
    )
    record = next(
        item
        for item in report["tasks"]
        if item["task_id"] == "lamport-bakery-model-checker"
    )

    task_id, package, contract, constants_only = module._validate_record(
        record,
        root=ROOT,
    )

    assert task_id == "lamport-bakery-model-checker"
    assert package == ROOT / "breadth-tasks/lamport-bakery-model-checker"
    assert contract.constants == ["MaxNat", "N"]
    assert contract.variables == ["num", "flag", "pc", "unchecked", "max", "nxt"]
    assert contract.config_scope_operators == {"NatOverride": "0 .. MaxNat"}
    assert "N = 2" in constants_only


def test_config_binding_report_may_carry_audited_nullary_overrides() -> None:
    module = _module()
    report = json.loads(
        (
            ROOT / "registry/declared-surface-configured-spec-first10-v1.json"
        ).read_text(encoding="utf-8")
    )
    record = next(
        item
        for item in report["tasks"]
        if item["task_id"] == "poison-pill-blocking-queue"
    )
    assert record["nullary_operator_overrides"] == {"Poison": "Poison"}

    task_id, _, contract, _ = module._validate_record(record, root=ROOT)

    assert task_id == "poison-pill-blocking-queue"
    assert contract.nullary_operator_overrides == {"Poison": "Poison"}


def _pass_record(
    root: Path,
    task_id: str,
    *,
    module_name: str,
    constant: bool,
    nullary_override: bool = False,
    nullary_override_value: str | None = None,
) -> dict:
    package = root / "breadth-tasks" / task_id
    imported = package / "upstream/spec"
    imported.mkdir(parents=True)
    constant_line = "CONSTANT Node\n" if constant else ""
    source = (
        f"---- MODULE {module_name} ----\n"
        f"{constant_line}"
        "VARIABLE state\n"
        + ("NoVal == CHOOSE x : TRUE\n" if nullary_override else "")
        + "Init == state = 0\n"
        "Next == state' = 1 - state\n"
        "====\n"
    ).encode()
    config_lines = []
    if constant:
        config_lines.append("CONSTANT Node = {n1}")
    if nullary_override:
        config_lines.append(
            f"CONSTANT NoVal = {nullary_override_value or 'NoVal'}"
        )
    config_lines.append("SPECIFICATION Spec")
    config = ("\n".join(config_lines) + "\n").encode()
    source_path = imported / f"{module_name}.tla"
    config_path = imported / f"{module_name}.cfg"
    source_path.write_bytes(source)
    config_path.write_bytes(config)
    manifest = {
        "task_id": task_id,
        "source": {
            "root": f"spec/{module_name}.tla",
            "configs": [f"spec/{module_name}.cfg"],
        },
        "local_files": [
            {
                "role": "root",
                "upstream_path": f"spec/{module_name}.tla",
                "local_path": f"upstream/spec/{module_name}.tla",
                "sha256": _sha256(source),
            },
            {
                "role": "config",
                "upstream_path": f"spec/{module_name}.cfg",
                "local_path": f"upstream/spec/{module_name}.cfg",
                "sha256": _sha256(config),
            },
        ],
    }
    (package / "breadth-task.yaml").write_text(
        yaml.safe_dump(manifest),
        encoding="utf-8",
    )
    module_start = source.index(module_name.encode())
    candidate = (
        source[:module_start]
        + b"Solution"
        + source[module_start + len(module_name) :]
    )
    constant_scope = []
    if constant:
        constant_scope.append("CONSTANT Node = {n1}")
    if nullary_override:
        constant_scope.append(
            f"CONSTANT NoVal = {nullary_override_value or 'NoVal'}"
        )
    constants_only = "\n".join(constant_scope)
    directions = {
        "oracle_behavior_in_candidate": {
            "verdict": "pass",
            "states_generated": 7,
            "distinct_states": 2,
            "depth": 2,
            "duration_seconds": 0.1,
        },
        "candidate_behavior_in_oracle": {
            "verdict": "pass",
            "states_generated": 7,
            "distinct_states": 2,
            "depth": 2,
            "duration_seconds": 0.2,
        },
    }
    record = {
        "task_id": task_id,
        "classification": "pass",
        "package_path": f"breadth-tasks/{task_id}",
        "manifest_path": f"breadth-tasks/{task_id}/breadth-task.yaml",
        "source_path": (
            f"breadth-tasks/{task_id}/upstream/spec/{module_name}.tla"
        ),
        "source_sha256": _sha256(source),
        "module_name": module_name,
        "header_rename": {
            "from": module_name,
            "to": "Solution",
            "byte_start": module_start,
            "source_sha256": _sha256(source),
            "candidate_sha256": _sha256(candidate),
            "reversible_header_only": True,
        },
        "config_local_path": f"upstream/spec/{module_name}.cfg",
        "config_upstream_path": f"spec/{module_name}.cfg",
        "config_sha256": _sha256(config),
        "constants": ["Node"] if constant else [],
        "variables": ["state"],
        "scope": {
            "constants_only": constants_only,
            "constants_only_sha256": _sha256(constants_only.encode()),
            "source_config_local_path": f"upstream/spec/{module_name}.cfg",
            "source_config_upstream_path": f"spec/{module_name}.cfg",
            "source_config_sha256": _sha256(config),
        },
        "directions": directions,
        "semantic_pass": True,
        "semantic_equivalence_assessed": True,
        "official_pass": None,
    }
    if nullary_override:
        probe = probe_module_for_test()
        if nullary_override_value is None:
            overrides, evidence = probe.infer_audited_nullary_self_overrides(
                record, root=root
            )
        else:
            overrides, evidence = (
                probe.infer_audited_nullary_model_value_overrides(
                    record, root=root
                )
            )
        record["nullary_operator_overrides"] = overrides
        record["nullary_operator_override_evidence"] = evidence
    return record


def probe_module_for_test():
    script = ROOT / "scripts/run_declared_surface_gold_probe.py"
    spec = importlib.util.spec_from_file_location(
        "declared_surface_probe_for_promotion_test", script
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _fixture(root: Path) -> tuple[Path, list[dict]]:
    records = [
        _pass_record(root, "pass-one", module_name="ProtocolOne", constant=True),
        {
            "task_id": "not-a-pass",
            "classification": "infrastructure_error",
        },
        _pass_record(root, "pass-two", module_name="ProtocolTwo", constant=False),
    ]
    report = {
        "schema_version": "1.0",
        "probe_version": "frozen-fixture-v1",
        "diagnostic_only": True,
        "official_pass": None,
        "tasks": records,
    }
    report_path = root / "frozen-report.json"
    report_path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return report_path, records


def test_plan_promotes_only_passing_records_deterministically(
    tmp_path: Path,
) -> None:
    module = _module()
    report_path, _ = _fixture(tmp_path)

    first, first_summary = module.plan_promotions(
        report_path,
        root=tmp_path,
        calibration_stubs=True,
    )
    second, second_summary = module.plan_promotions(
        report_path,
        root=tmp_path,
        calibration_stubs=True,
    )

    assert first == second
    assert first_summary == second_summary
    assert first_summary["promoted_task_ids"] == ["pass-one", "pass-two"]
    assert first_summary["passing_records"] == 2
    assert first_summary["official_pass"] is None
    assert len(first) == 6
    assert not any("not-a-pass" in str(item.path) for item in first)


def test_execute_writes_exact_contract_scope_and_evidence_stubs(
    tmp_path: Path,
) -> None:
    module = _module()
    report_path, _ = _fixture(tmp_path)
    planned, summary = module.plan_promotions(
        report_path,
        root=tmp_path,
        calibration_stubs=True,
    )

    module.execute_promotions(planned)

    first = tmp_path / "breadth-tasks/pass-one"
    contract = yaml.safe_load(
        (first / "semantic-contract.yaml").read_text(encoding="utf-8")
    )
    assert contract["oracle_module"] == "ProtocolOne"
    assert contract["constants"] == ["Node"]
    assert contract["variables"] == ["state"]
    assert (first / "semantic-small.cfg").read_bytes() == (
        b"CONSTANT Node = {n1}\n"
    )
    second = tmp_path / "breadth-tasks/pass-two"
    assert (second / "semantic-small.cfg").read_bytes() == b""
    stub = (
        tmp_path
        / "docs/archive/calibration/pass-one-bounded-semantic-gold.md"
    ).read_text(encoding="utf-8")
    assert summary["report_sha256"] in stub
    assert "Official pass: `null`" in stub
    assert "7 | 2 | 2 | 0.1" in stub


def test_existing_destination_fails_before_any_other_write(
    tmp_path: Path,
) -> None:
    module = _module()
    report_path, _ = _fixture(tmp_path)
    existing = tmp_path / "breadth-tasks/pass-two/semantic-contract.yaml"
    existing.write_text("user-owned\n", encoding="utf-8")

    with pytest.raises(FileExistsError, match="already exist"):
        module.plan_promotions(report_path, root=tmp_path)

    assert existing.read_text(encoding="utf-8") == "user-owned\n"
    assert not (
        tmp_path / "breadth-tasks/pass-one/semantic-contract.yaml"
    ).exists()


@pytest.mark.parametrize("drift", ["source", "config"])
def test_source_or_config_hash_drift_fails_closed(
    tmp_path: Path,
    drift: str,
) -> None:
    module = _module()
    report_path, records = _fixture(tmp_path)
    record = records[0]
    relative = (
        record["source_path"]
        if drift == "source"
        else f"{record['package_path']}/{record['config_local_path']}"
    )
    (tmp_path / relative).write_bytes(b"drift\n")

    with pytest.raises(ValueError, match="hash drift"):
        module.plan_promotions(report_path, root=tmp_path)


def test_report_metadata_and_scope_must_match_exact_evidence(
    tmp_path: Path,
) -> None:
    module = _module()
    report_path, records = _fixture(tmp_path)
    records[0]["scope"]["constants_only"] = "CONSTANT Node = {other}"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["tasks"] = records
    report_path.write_text(json.dumps(report), encoding="utf-8")

    with pytest.raises(ValueError, match="constants-only scope"):
        module.plan_promotions(report_path, root=tmp_path)


def test_declared_surface_metadata_must_match_exact_root(tmp_path: Path) -> None:
    module = _module()
    report_path, records = _fixture(tmp_path)
    records[0]["variables"] = ["otherState"]
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["tasks"] = records
    report_path.write_text(json.dumps(report), encoding="utf-8")

    with pytest.raises(ValueError, match="audited.*surface differs"):
        module.plan_promotions(report_path, root=tmp_path)


def test_promotion_accepts_rederived_extends_exported_state(tmp_path: Path) -> None:
    module = _module()
    record = _pass_record(
        tmp_path,
        "exported-state-pass",
        module_name="Model",
        constant=False,
    )
    package = tmp_path / record["package_path"]
    root_path = tmp_path / record["source_path"]
    base_path = root_path.with_name("Base.tla")
    base = (
        b"---- MODULE Base ----\n"
        b"VARIABLE state\n"
        b"Init == state = 0\n"
        b"Next == state' = state\n"
        b"====\n"
    )
    source = b"---- MODULE Model ----\nEXTENDS Base\n====\n"
    base_path.write_bytes(base)
    root_path.write_bytes(source)
    manifest_path = package / "breadth-task.yaml"
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    manifest["local_files"][0]["sha256"] = _sha256(source)
    manifest["local_files"].insert(
        0,
        {
            "role": "dependency",
            "upstream_path": "spec/Base.tla",
            "local_path": "upstream/spec/Base.tla",
            "sha256": _sha256(base),
        },
    )
    manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
    module_start = source.index(b"Model")
    candidate = source[:module_start] + b"Solution" + source[module_start + 5 :]
    record["source_sha256"] = _sha256(source)
    record["header_rename"] = {
        "from": "Model",
        "to": "Solution",
        "byte_start": module_start,
        "source_sha256": _sha256(source),
        "candidate_sha256": _sha256(candidate),
        "reversible_header_only": True,
    }
    exported = module.infer_exported_state_variables(record, root=tmp_path)
    record["init_next_operator_evidence"] = {
        "mode": module.SANY_OPERATOR_EXPORT_MODE,
        "state_variables": exported,
    }
    report_path = tmp_path / "exported-state-report.json"
    report_path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "probe_version": "exported-state-fixture-v1",
                "diagnostic_only": True,
                "official_pass": None,
                "tasks": [record],
            }
        ),
        encoding="utf-8",
    )

    planned, _ = module.plan_promotions(report_path, root=tmp_path)
    contract_file = next(
        item for item in planned if item.kind == "semantic_contract"
    )
    assert yaml.safe_load(contract_file.content)["variables"] == ["state"]


def test_passing_record_path_traversal_and_official_verdict_fail_closed(
    tmp_path: Path,
) -> None:
    module = _module()
    report_path, records = _fixture(tmp_path)
    records[0]["package_path"] = "../outside"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["tasks"] = records
    report_path.write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(ValueError, match="normalized relative path"):
        module.plan_promotions(report_path, root=tmp_path)

    records[0]["package_path"] = "breadth-tasks/pass-one"
    records[0]["official_pass"] = True
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["tasks"] = records
    report_path.write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(ValueError, match="official_pass must remain null"):
        module.plan_promotions(report_path, root=tmp_path)


def test_dry_run_cli_validates_without_writing(tmp_path: Path) -> None:
    report_path, _ = _fixture(tmp_path)

    result = subprocess.run(
        [
            "uv",
            "run",
            "python",
            str(SCRIPT),
            str(report_path),
            "--root",
            str(tmp_path),
            "--calibration-stubs",
            "--dry-run",
        ],
        cwd=ROOT,
        capture_output=True,
        check=True,
        text=True,
    )
    summary = json.loads(result.stdout)

    assert summary["promoted_task_ids"] == ["pass-one", "pass-two"]
    assert not (
        tmp_path / "breadth-tasks/pass-one/semantic-contract.yaml"
    ).exists()
    assert not (tmp_path / "docs").exists()


def test_promotion_preserves_rederived_nullary_override_mapping(
    tmp_path: Path,
) -> None:
    module = _module()
    record = _pass_record(
        tmp_path,
        "override-pass",
        module_name="OverrideProtocol",
        constant=False,
        nullary_override=True,
    )
    report = {
        "schema_version": "1.0",
        "probe_version": "override-fixture-v1",
        "diagnostic_only": True,
        "official_pass": None,
        "execution": {"audited_nullary_self_override_retry": True},
        "tasks": [record],
    }
    report_path = tmp_path / "override-report.json"
    report_path.write_text(json.dumps(report), encoding="utf-8")

    planned, _ = module.plan_promotions(report_path, root=tmp_path)
    contract_file = next(
        item for item in planned if item.kind == "semantic_contract"
    )
    contract = yaml.safe_load(contract_file.content)

    assert contract["nullary_operator_overrides"] == {"NoVal": "NoVal"}


def test_promotion_preserves_rederived_nullary_model_value_override(
    tmp_path: Path,
) -> None:
    module = _module()
    record = _pass_record(
        tmp_path,
        "model-value-override-pass",
        module_name="OverrideProtocol",
        constant=False,
        nullary_override=True,
        nullary_override_value="missing",
    )
    report = {
        "schema_version": "1.0",
        "probe_version": "model-value-override-fixture-v1",
        "diagnostic_only": True,
        "official_pass": None,
        "execution": {
            "audited_nullary_model_value_override_retry": True,
        },
        "tasks": [record],
    }
    report_path = tmp_path / "model-value-override-report.json"
    report_path.write_text(json.dumps(report), encoding="utf-8")

    planned, _ = module.plan_promotions(report_path, root=tmp_path)
    contract_file = next(
        item for item in planned if item.kind == "semantic_contract"
    )
    contract = yaml.safe_load(contract_file.content)

    assert contract["nullary_operator_overrides"] == {"NoVal": "missing"}


def test_promotion_rejects_tampered_nullary_override_evidence(
    tmp_path: Path,
) -> None:
    module = _module()
    record = _pass_record(
        tmp_path,
        "override-pass",
        module_name="OverrideProtocol",
        constant=False,
        nullary_override=True,
    )
    record["nullary_operator_override_evidence"]["assignments"][0][
        "source_line"
    ] += 1
    report_path = tmp_path / "override-report.json"
    report_path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "probe_version": "override-fixture-v1",
                "diagnostic_only": True,
                "official_pass": None,
                "execution": {
                    "audited_nullary_self_override_retry": True
                },
                "tasks": [record],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="override evidence differs"):
        module.plan_promotions(report_path, root=tmp_path)
