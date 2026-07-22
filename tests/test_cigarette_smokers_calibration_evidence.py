from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "breadth-tasks/cigarette-smokers-synchronization"


def load_script(name: str):
    path = ROOT / "scripts" / name
    spec = importlib.util.spec_from_file_location(name.removesuffix(".py"), path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_source_property_audit_passes_both_exact_config_bindings() -> None:
    audit = json.loads(
        (PACKAGE / "candidate-property-robustness-audit.json").read_text(encoding="utf-8")
    )
    assert audit["diagnostic_only"] is True
    assert audit["official_pass"] is None
    safety = audit["configured_safety"]
    assert safety["invariants"] == ["TypeOK", "AtMostOne"]
    assert safety["all_passed"] is True
    assert safety["all_counts_identical"] is True
    assert [record["role"] for record in safety["runs"]] == [
        "candidate_checker_binding", "candidate_direct_binding", "source_direct_binding",
    ]
    assert all(
        (record["states_generated"], record["distinct_states"], record["depth"]) == (15, 6, 2)
        and record["verdict"] == "pass_exhausted"
        for record in safety["runs"]
    )
    assert audit["source_authored_controls"] == {
        "mutant_controls": 0, "negative_control_configs": 0, "total_configs": 2,
    }
    assert audit["claims"] == {"calibration_acceptance": None, "official_pass": None}


def test_direct_upstream_config_is_exact_hash_pinned() -> None:
    audit = json.loads(
        (PACKAGE / "candidate-property-robustness-audit.json").read_text(encoding="utf-8")
    )
    configs = audit["inputs"]["configs"]
    assert set(configs) == {"checker", "direct"}
    for record in configs.values():
        path = ROOT / record["path"]
        assert path.is_file()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"]
        assert "/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/" in record["immutable_url"]
        assert record["specification"] == "Spec"
        assert record["invariants"] == ["TypeOK", "AtMostOne"]
        assert record["properties"] == []
    assert configs["direct"]["sha256"] == "1d3b7af9618a5ed95a4a27562827259196706c3ec5e2976f3a171938757ac3f8"


def test_fairness_and_scope_gaps_remain_fail_closed() -> None:
    audit = json.loads(
        (PACKAGE / "candidate-property-robustness-audit.json").read_text(encoding="utf-8")
    )
    assert audit["inputs"]["fairness"] == {
        "base_specification": "Spec",
        "configured_by_upstream": False,
        "exact_added_term": "WF_vars(Next)",
        "fair_specification": "FairSpec",
        "source_temporal_property_for_discrimination": None,
    }
    assert audit["robustness"] == {
        "all_counts_identical": True,
        "alternate_upstream_finite_scope_available": False,
        "checker_substitution_binding_passed": True,
        "direct_constant_binding_passed": True,
        "same_scope_source_authored_config_bindings": 2,
    }
    assert audit["limitations"] == {
        "alternate_finite_scope_available_upstream": False,
        "fairness_discrimination_complete": False,
        "mutant_gate_complete": False,
        "required_retained_mutants": 12,
        "retained_source_authored_mutants": 0,
        "robustness_gate_complete": False,
        "upstream_config_selects_fair_spec": False,
        "upstream_temporal_property_available": False,
    }


def test_joined_calibration_dossier_is_deterministic_and_not_accepted() -> None:
    builder = load_script("build_cigarette_smokers_calibration_evidence.py")
    output = PACKAGE / "calibration-evidence.yaml"
    assert output.read_bytes() == builder.rendered()
    dossier = yaml.safe_load(output.read_text(encoding="utf-8"))
    assert dossier["summary"] == {
        "required_check_count": 12,
        "passed_check_count": 9,
        "incomplete_checks": [
            "protocol_mutant_discrimination",
            "liveness_and_fairness_when_applicable",
            "constant_and_permutation_robustness",
        ],
        "required_checks_complete": False,
        "independent_reviews_complete": False,
        "calibration_accepted": False,
        "official_pass": None,
    }
    assert dossier["reviews"] == {"required": 2, "completed": 0, "state": "missing"}
    assert dossier["checks"]["hidden_safety_properties"]["state"] == "pass"
    assert dossier["checks"]["protocol_mutant_discrimination"]["state"] == "incomplete"


def test_property_builder_fails_closed_on_direct_config_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    builder = load_script("audit_cigarette_smokers_candidate_properties.py")
    corrupt = tmp_path / "CigaretteSmokers.cfg"
    corrupt.write_bytes(builder.DIRECT_CONFIG.read_bytes() + b"\n")
    expected = builder.EXPECTED_HASHES.pop(builder.DIRECT_CONFIG)
    monkeypatch.setattr(builder, "DIRECT_CONFIG", corrupt)
    builder.EXPECTED_HASHES[corrupt] = expected
    with pytest.raises(ValueError, match="pinned upstream hash differs"):
        builder.validate_sources()
