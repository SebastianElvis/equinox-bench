from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "breadth-tasks/kame-separate-counts-orphan-chain"


def load_script(name: str):
    path = ROOT / "scripts" / name
    spec = importlib.util.spec_from_file_location(name.removesuffix(".py"), path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_source_property_and_negative_control_audit_is_exact() -> None:
    audit = json.loads(
        (PACKAGE / "candidate-property-robustness-audit.json").read_text(encoding="utf-8")
    )
    assert audit["diagnostic_only"] is True
    assert audit["official_pass"] is None
    assert audit["properties"]["safety"]["verdict"] == "pass_exhausted"
    assert audit["properties"]["liveness"]["verdict"] == "pass_exhausted"
    negative = audit["properties"]["unsafe_live_removal"]
    assert negative["verdict"] == "expected_invariant_counterexample"
    assert negative["violated_invariant"] == "Inv_NoBadRelease"
    assert audit["source_authored_negative_control"] == {
        "config": "unsafe_live_removal",
        "constant_change": {"AllowLiveRemoval": True},
        "counts_as_retained_mutant": True,
        "expected_and_observed": "Inv_NoBadRelease counterexample",
    }
    assert audit["robustness"]["tested_count"] == 6
    assert audit["robustness"]["all_passed_with_identical_counts"] is True
    assert audit["limitations"] == {
        "alternate_finite_scope_available_upstream": False,
        "fairness_discrimination_complete": False,
        "fairness_negative_control_available_upstream": False,
        "mutant_gate_complete": False,
        "required_retained_mutants": 12,
        "retained_source_authored_mutants": 1,
        "robustness_gate_complete": False,
    }
    assert audit["claims"] == {"calibration_acceptance": None, "official_pass": None}


def test_imported_upstream_configs_are_hash_pinned_and_linked() -> None:
    audit = json.loads(
        (PACKAGE / "candidate-property-robustness-audit.json").read_text(encoding="utf-8")
    )
    for record in audit["inputs"]["upstream_configs"].values():
        path = ROOT / record["path"]
        assert path.is_file()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"]
        assert "/blob/0cd6abf5a65baa5d99267e6cb7b268e0a120dccc/" in record["immutable_url"]


def test_joined_dossier_is_deterministic_and_fail_closed() -> None:
    builder = load_script("build_kame_orphan_chain_calibration_evidence.py")
    output = PACKAGE / "calibration-evidence.yaml"
    assert output.read_bytes() == builder.rendered()
    dossier = yaml.safe_load(output.read_text(encoding="utf-8"))
    summary = dossier["summary"]
    assert summary == {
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
    assert dossier["checks"]["positive_and_negative_trace_discrimination"]["state"] == "pass"
    assert dossier["checks"]["protocol_mutant_discrimination"]["state"] == "incomplete"


def test_property_builder_fails_closed_on_source_config_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    builder = load_script("audit_kame_orphan_chain_candidate_properties.py")
    corrupt = tmp_path / "unsafe.cfg"
    source = builder.CONFIGS["unsafe_live_removal"][0]
    corrupt.write_bytes(source.read_bytes() + b"\n")
    monkeypatch.setitem(
        builder.CONFIGS, "unsafe_live_removal", (corrupt, builder.CONFIGS["unsafe_live_removal"][1])
    )
    with pytest.raises(ValueError, match="upstream config hash differs"):
        builder.validate_source_configs()
