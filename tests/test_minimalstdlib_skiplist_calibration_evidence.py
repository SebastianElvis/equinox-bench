from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "breadth-tasks/minimalstdlib-lockfree-skiplist-reclamation"


def load_generator():
    path = ROOT / "scripts/build_minimalstdlib_skiplist_calibration_evidence.py"
    spec = importlib.util.spec_from_file_location("skiplist_calibration_generator_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_skiplist_calibration_dossier_is_deterministic_and_fail_closed() -> None:
    generator = load_generator()
    output = PACKAGE / "calibration-evidence.yaml"
    assert output.read_bytes() == generator.rendered()
    dossier = yaml.safe_load(output.read_text(encoding="utf-8"))
    checks = dossier["checks"]
    assert checks["exact_finite_binding_both_directions"]["state"] == "pass"
    assert checks["required_action_reachability"]["state"] == "fail"
    assert checks["required_action_reachability"]["reason"] == (
        "one_required_action_unreachable_in_every_pinned_upstream_config"
    )
    action_evidence = checks["required_action_reachability"]["evidence"]
    assert action_evidence["exact_deadlock_scope_coverage_state"] == "pass"
    assert action_evidence["unreachable_in_exact_scope"] == [
        "RemoveBottomStolenByOther",
        "RemoveMarkGotoRetry",
    ]
    assert action_evidence["multi_config"]["recovered_by_other_pinned_configs"] == [
        "RemoveBottomStolenByOther"
    ]
    assert action_evidence["required_actions_missing_in_all_pinned_upstream_configs"] == [
        "RemoveMarkGotoRetry"
    ]
    assert action_evidence["replacement_or_upstream_fix_required"] is True
    for name in (
        "positive_and_negative_trace_discrimination",
        "protocol_mutant_discrimination",
        "hidden_safety_properties",
        "liveness_and_fairness",
        "multiple_upstream_configurations",
    ):
        assert checks[name]["state"] == "pass"
    assert checks["constant_and_permutation_robustness"]["state"] == "partial"
    assert checks["independent_reviews"]["state"] == "missing"
    assert dossier["summary"] == {
        "required_checks_complete": False,
        "missing_or_partial_checks": [
            "required_action_reachability",
            "constant_and_permutation_robustness",
            "independent_reviews",
        ],
        "independent_reviews_complete": False,
        "eligible_for_accepted_calibration_decision": False,
        "calibration_accepted": False,
        "official_pass": None,
    }


def test_skiplist_calibration_rejects_corrupt_referenced_hash() -> None:
    generator = load_generator()
    source = PACKAGE / "upstream/tlaplus/lockfree_skiplist/LockfreeSkiplist.tla"
    with pytest.raises(ValueError, match="referenced hash differs"):
        generator.checked_ref(
            {"path": source.relative_to(ROOT).as_posix(), "sha256": "0" * 64},
            "corrupt source",
        )


def test_skiplist_calibration_rejects_corrupt_trace_result_digest(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    generator = load_generator()
    original = generator.load_json
    audit_path = PACKAGE / "trace-replay-audit.json"
    corrupt = copy.deepcopy(original(audit_path))
    corrupt["records"]["positive-001"]["result_digest"] = "sha256:" + "0" * 64

    def replacement(path: Path):
        return corrupt if path == audit_path else original(path)

    monkeypatch.setattr(generator, "load_json", replacement)
    with pytest.raises(ValueError, match="trace corpus audit binding differs"):
        generator.validate_trace_bases_and_replay()


def test_skiplist_calibration_rejects_corrupt_mutant_difference(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    generator = load_generator()
    original = generator.load_json
    suite_path = PACKAGE / "source-mutant-suite.json"
    corrupt = copy.deepcopy(original(suite_path))
    difference = corrupt["mutants"][0]["distinguishing_witness"]["designated_difference"]
    difference["present_in_exact"] = True

    def replacement(path: Path):
        return corrupt if path == suite_path else original(path)

    monkeypatch.setattr(generator, "load_json", replacement)
    with pytest.raises(ValueError, match="mutant machine difference differs"):
        generator.validate_mutants()


def test_skiplist_dossier_contains_no_official_or_accepted_claim() -> None:
    dossier = yaml.safe_load((PACKAGE / "calibration-evidence.yaml").read_text(encoding="utf-8"))
    encoded = json.dumps(dossier)
    assert '"official_pass": null' in encoded
    assert dossier["summary"]["calibration_accepted"] is False
    assert dossier["summary"]["eligible_for_accepted_calibration_decision"] is False
