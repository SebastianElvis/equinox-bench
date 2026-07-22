from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_calibration_evidence.py"
TASK_ID = "cactus-double-buffer"
DOSSIER = ROOT / "breadth-tasks" / TASK_ID / "calibration-evidence.yaml"


def load_module():
    spec = importlib.util.spec_from_file_location("calibration_evidence", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_cactus_calibration_evidence_is_deterministic() -> None:
    subprocess.run(
        ["uv", "run", "python", str(SCRIPT), "--task-id", TASK_ID, "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_cactus_dossier_passes_only_mechanically_proven_checks() -> None:
    dossier = yaml.safe_load(DOSSIER.read_text(encoding="utf-8"))
    checks = dossier["checks"]
    policy = yaml.safe_load(
        (ROOT / "registry" / "calibration-decisions.yaml").read_text(encoding="utf-8")
    )
    assert set(checks) == set(policy["required_checks"])
    assert {
        name for name, value in checks.items() if value["state"] == "pass"
    } == {
        "pinned_source_and_license",
        "exact_finite_config",
        "observable_state_binding",
        "init_next_binding",
        "constants_substitutions_and_constraints",
        "exact_identity_both_directions",
        "required_action_reachability",
        "positive_and_negative_trace_discrimination",
        "protocol_mutant_discrimination",
        "hidden_safety_properties",
        "liveness_and_fairness_when_applicable",
    }
    assert checks["hidden_safety_properties"]["state"] == "pass"
    assert checks["hidden_safety_properties"]["evidence"]["upstream_assertion_check"] == "pass"
    assert checks["hidden_safety_properties"]["evidence"]["candidate_evaluator_binding"][
        "header_only_candidate_validated"
    ] is True
    assert len(checks["hidden_safety_properties"]["evidence"]["reachable_assertions"]) == 3
    assert len(
        checks["hidden_safety_properties"]["evidence"][
            "assertions_without_reachability_evidence"
        ]
    ) == 0
    assert checks["protocol_mutant_discrimination"]["evidence"][
        "retained_mutant_count"
    ] == 12
    assert checks["liveness_and_fairness_when_applicable"]["state"] == "pass"
    assert dossier["summary"]["required_checks_complete"] is False
    assert dossier["summary"]["independent_reviews_complete"] is False
    assert dossier["summary"]["eligible_for_accepted_calibration_decision"] is False
    assert dossier["summary"]["official_pass"] is None


def test_identity_validation_fails_closed_on_one_direction() -> None:
    module = load_module()
    report = yaml.safe_load(
        (ROOT / "breadth-tasks" / TASK_ID / "exact-source-identity.json").read_text()
    )
    del report["tasks"][0]["directions"]["candidate_behavior_in_oracle"]
    with pytest.raises(ValueError, match="bidirectional exact identity did not pass"):
        module.exact_identity_record(TASK_ID, report)


def test_build_fails_closed_while_required_evidence_is_missing() -> None:
    module = load_module()
    assert module.build(TASK_ID)["summary"]["required_checks_complete"] is False
