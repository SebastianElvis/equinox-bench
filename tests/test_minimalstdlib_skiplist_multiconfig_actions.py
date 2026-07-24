from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "src/tla_dataset_curator/evidence/audit_minimalstdlib_skiplist_multiconfig_actions.py"
PACKAGE = ROOT / "dataset/tasks/minimalstdlib-lockfree-skiplist-reclamation"
REPORT = PACKAGE / "multi-config-action-reachability.json"


def load_auditor():
    spec = importlib.util.spec_from_file_location("skiplist_multiconfig_actions", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_multiconfig_action_report_is_pinned_and_compact() -> None:
    module = load_auditor()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["task_id"] == module.TASK_ID
    assert report["artifact_kind"] == "unchanged_upstream_multiconfig_action_reachability"
    assert report["diagnostic_only"] is True
    assert report["official_pass"] is None
    assert report["generation"] == {
        "action_counts_from": "TLC_coverage_1_operator_counts",
        "full_graphs_persisted": False,
        "generator": {
            "path": "src/tla_dataset_curator/evidence/audit_minimalstdlib_skiplist_multiconfig_actions.py",
            "sha256": digest(SCRIPT),
        },
        "invented_scope": False,
        "source_or_config_modified": False,
    }
    assert report["provenance"]["docker_image_id"] == module.PINNED_IMAGE_ID
    assert report["provenance"]["tla_tools_version"] == "1.7.4"
    assert report["execution"]["network"] == "none"
    assert report["execution"]["source_candidate_runs"] == 10
    assert not list(PACKAGE.glob("*action*.dot"))


def test_all_config_hashes_and_source_candidate_counts_match() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    expected_cases = {
        "deadlock": (12487, 27609),
        "interrupt_reentrancy": (1011937, 3535357),
        "liveness": (469, 789),
        "remove_liveness": (14, 19),
        "remove_mark_livelock": (14, 19),
    }
    assert {case["case_id"] for case in report["cases"]} == set(expected_cases)
    for case in report["cases"]:
        config = ROOT / case["config"]["path"]
        assert case["config"]["sha256"] == digest(config)
        assert case["config"]["bytes_unchanged"] is True
        assert case["source_candidate_exact_match"] is True
        assert case["source"] == case["candidate"]
        assert case["source"]["complete_exhaustive_search"] is True
        assert case["source"]["states_left_on_queue"] == 0
        expected_distinct, expected_generated = expected_cases[case["case_id"]]
        assert case["source"]["distinct_states"] == expected_distinct
        assert case["source"]["states_generated"] == expected_generated
        assert set(case["source"]["action_counts"]) == {
            item["name"] for item in report["required_actions"]
        }
    assert report["aggregate_source_counts"] == report["aggregate_candidate_counts"]


def test_other_upstream_configs_recover_only_one_missing_action() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    cases = {case["case_id"]: case for case in report["cases"]}
    deadlock = cases["deadlock"]["source"]["action_counts"]
    interrupt = cases["interrupt_reentrancy"]["source"]["action_counts"]
    assert deadlock["RemoveBottomStolenByOther"] == 0
    assert deadlock["RemoveMarkGotoRetry"] == 0
    assert interrupt["RemoveBottomStolenByOther"] == 71868
    assert all(
        case["source"]["action_counts"]["RemoveMarkGotoRetry"] == 0
        for case in report["cases"]
    )
    assert report["summary"] == {
        "every_required_action_reachable": False,
        "missing_action_count": 1,
        "missing_in_all_pinned_configs": ["RemoveMarkGotoRetry"],
        "missing_in_exact_deadlock_config": [
            "RemoveBottomStolenByOther",
            "RemoveMarkGotoRetry",
        ],
        "pinned_config_count": 5,
        "reachable_action_count": 20,
        "recovered_by_other_pinned_configs": ["RemoveBottomStolenByOther"],
        "required_action_count": 21,
    }


def test_task_is_ineligible_without_inventing_a_scope() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["calibration_eligibility"] == {
        "accepted_calibration_eligible": False,
        "every_required_action_gate": "fail",
        "invented_scope_permitted": False,
        "reason": "RemoveMarkGotoRetry is unreachable in every unchanged upstream finite config",
        "replacement_or_upstream_fix_required": True,
    }
    assert report["claims"] == {
        "all_config_bytes_unchanged": True,
        "all_ten_source_candidate_runs_exhausted": True,
        "official_benchmark_pass": None,
        "source_candidate_action_counts_match": True,
        "unbounded_action_unreachability": False,
    }
