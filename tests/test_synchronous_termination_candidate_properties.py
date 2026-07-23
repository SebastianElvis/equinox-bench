from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "breadth-tasks/synchronous-termination-abstraction"
SCRIPT = ROOT / "scripts/audit_synchronous_termination_candidate_properties.py"
REPORT = PACKAGE / "candidate-property-robustness-audit.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_auditor():
    spec = importlib.util.spec_from_file_location("sync_termination_properties", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_property_audit_uses_only_exact_pinned_inputs() -> None:
    module = load_auditor()
    report = load_report()
    assert report["task_id"] == module.TASK_ID
    assert report["artifact_kind"] == "exact_candidate_configured_property_and_robustness_audit"
    assert report["diagnostic_only"] is True
    assert report["official_pass"] is None
    assert report["generation"] == {
        "candidate_change": "module_header_SyncTerminationDetection_to_Solution_only",
        "derived_unfair_config_created": False,
        "fail_closed": True,
        "full_graph_persisted": False,
        "generator": {
            "path": "scripts/audit_synchronous_termination_candidate_properties.py",
            "sha256": digest(SCRIPT),
        },
        "source_or_config_modified": False,
        "transitions_predicates_or_scopes_invented": False,
    }
    for key in ("source", "config", "manifest", "semantic_contract", "exact_identity"):
        reference = report["inputs"][key]
        assert digest(ROOT / reference["path"]) == reference["sha256"]
    assert report["inputs"]["config"]["bytes_unchanged"] is True
    assert report["inputs"]["configured"] == {
        "constants": {"N": 7},
        "invariants": ["TypeOK", "TDCorrect"],
        "properties": ["Quiescence", "Liveness"],
        "specification": "Spec",
    }
    identity = json.loads((ROOT / report["inputs"]["exact_identity"]["path"]).read_text())
    task = next(item for item in identity["tasks"] if item["task_id"] == module.TASK_ID)
    assert report["inputs"]["candidate_sha256"] == task["header_rename"]["candidate_sha256"]


def test_exact_candidate_passes_configured_safety_and_liveness() -> None:
    report = load_report()
    configured = report["configured_candidate"]
    assert configured["source"] == configured["candidate"]
    assert configured["source_candidate_result_match"] is True
    assert configured["source_candidate_projected_graph_match"] is True
    result = configured["candidate"]
    assert result == {
        "action_counts": {
            "DetectTermination": 4,
            "Terminate": 455,
            "Wakeup": 3136,
        },
        "complete_exhaustive_search": True,
        "configured_invariant_coverage": {"TDCorrect": 129, "TypeOK": 129},
        "configured_liveness_verdict": "pass",
        "configured_safety_verdict": "pass",
        "configured_temporal_properties_checked": ["Quiescence", "Liveness"],
        "distinct_states": 129,
        "exit_code": 0,
        "search_depth": 1,
        "states_generated": 3722,
        "states_left_on_queue": 0,
        "temporal_operator_coverage_counters_emitted": False,
    }
    assert configured["safety_gate"] == "pass"
    assert configured["liveness_under_configured_fairness_gate"] == "pass"
    assert configured["configured_fairness"] == "WF_vars(DetectTermination)"


def test_fairness_discrimination_is_explicitly_unsupported() -> None:
    report = load_report()
    fairness = report["fairness_discrimination"]
    assert fairness == {
        "calibration_fairness_discrimination_gate": "not_satisfied",
        "invented_unfair_predicate_or_config": False,
        "reason": (
            "the only pinned config selects the fair Spec, and the source defines no unfair "
            "behavior specification or designated unfair/faulty case"
        ),
        "source_defined_behavior_specifications": ["Spec"],
        "state": "unsupported",
        "unfair_candidate_run_performed": False,
    }
    assert report["calibration_support"] == {
        "accepted_calibration_eligible_from_this_report_alone": False,
        "bounded_participant_permutation_robustness": "pass",
        "configured_liveness_under_source_fairness": "pass",
        "configured_safety": "pass",
        "fairness_discrimination": "unsupported",
    }


def test_report_does_not_claim_unsupported_calibration_gates() -> None:
    report = load_report()
    assert report["claims"] == {
        "both_configured_runs_exhausted": True,
        "bounded_N7_participant_permutation_automorphism": True,
        "fairness_discrimination_proved": False,
        "official_benchmark_pass": None,
        "source_candidate_configured_results_match": True,
        "unbounded_or_cross_scope_robustness": False,
    }
