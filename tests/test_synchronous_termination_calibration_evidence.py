from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "synchronous-termination-abstraction"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
SCRIPT = ROOT / "scripts/build_synchronous_termination_calibration_evidence.py"
DOSSIER = PACKAGE / "calibration-evidence.yaml"


def load_generator():
    spec = importlib.util.spec_from_file_location("sync_termination_calibration", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_calibration_dossier_is_deterministic() -> None:
    subprocess.run([sys.executable, str(SCRIPT), "--check"], cwd=ROOT, check=True)


def test_dossier_passes_only_complete_machine_checks() -> None:
    value = yaml.safe_load(DOSSIER.read_text(encoding="utf-8"))
    checks = value["checks"]
    assert value["task_id"] == TASK_ID
    assert {name for name, item in checks.items() if item["state"] == "pass"} == {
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
    }
    replay = checks["positive_and_negative_trace_discrimination"]["evidence"][
        "candidate_replay"
    ]
    if (PACKAGE / "trace-replay-audit.json").is_file():
        assert replay["state"] == "pass"
        assert checks["positive_and_negative_trace_discrimination"]["state"] == "pass"
    else:
        assert replay["state"] == "pending"
        assert checks["positive_and_negative_trace_discrimination"]["state"] == "partial"
    assert checks["liveness_and_fairness_when_applicable"]["state"] == "partial"
    assert checks["liveness_and_fairness_when_applicable"]["evidence"][
        "fairness_discrimination"
    ]["state"] == "unsupported"
    assert checks["constant_and_permutation_robustness"]["state"] == "partial"
    assert checks["constant_and_permutation_robustness"]["evidence"][
        "alternate_scope"
    ]["state"] == "unsupported"
    assert value["reviews"] == {"required": 2, "completed": 0, "state": "missing"}
    assert value["summary"]["required_checks_complete"] is False
    assert value["summary"]["calibration_accepted"] is False
    assert value["summary"]["eligible_for_accepted_calibration_decision"] is False
    assert value["summary"]["official_pass"] is None


def test_identity_corruption_fails_closed() -> None:
    module = load_generator()
    report = json.loads((PACKAGE / "exact-source-identity.json").read_text())
    del report["tasks"][0]["directions"]["candidate_behavior_in_oracle"]
    with pytest.raises(ValueError, match="bidirectional exact identity did not pass"):
        module.exact_identity_record(report)


def test_mutant_witness_corruption_fails_closed() -> None:
    module = load_generator()
    suite = json.loads((PACKAGE / "source-mutant-suite.json").read_text())
    broken = deepcopy(suite)
    difference = broken["mutants"][0]["distinguishing_witness"][
        "designated_difference"
    ]
    difference["present_in_mutant"] = difference["present_in_exact"]
    with pytest.raises(ValueError, match="machine edge witness"):
        module.validate_mutants(broken)


def test_fairness_overclaim_fails_closed() -> None:
    module = load_generator()
    audit = json.loads(
        (PACKAGE / "candidate-property-robustness-audit.json").read_text()
    )
    broken = deepcopy(audit)
    broken["fairness_discrimination"]["state"] = "pass"
    broken["fairness_discrimination"][
        "calibration_fairness_discrimination_gate"
    ] = "pass"
    broken["claims"]["fairness_discrimination_proved"] = True
    with pytest.raises(ValueError, match="fairness evidence does not fail closed"):
        module.validate_properties(broken)


def test_build_remains_unaccepted() -> None:
    module = load_generator()
    value = module.build()
    assert value["summary"]["required_checks_complete"] is False
    assert value["summary"]["calibration_accepted"] is False
    assert value["summary"]["official_pass"] is None
