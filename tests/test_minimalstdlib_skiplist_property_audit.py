from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "minimalstdlib-lockfree-skiplist-reclamation"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
REPORT = PACKAGE / "candidate-property-audit.json"
SCRIPT = ROOT / "scripts/run_minimalstdlib_skiplist_property_audit.py"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_skiplist_property_audit_reproduces_exactly() -> None:
    subprocess.run(
        [
            "uv",
            "run",
            "python",
            str(SCRIPT),
            "--image",
            "sha256:77ca0d1d8ae814dc1f5e2331cde6915e068b1477162a7017487979a2f2b5a30a",
            "--check",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_skiplist_property_audit_uses_only_pinned_exact_inputs() -> None:
    report = load_report()
    identity = json.loads((PACKAGE / "exact-source-identity.json").read_text())
    manifest = yaml.safe_load((PACKAGE / "breadth-task.yaml").read_text())
    config_files = {
        item["local_path"]: item["sha256"]
        for item in manifest["local_files"]
        if item["role"] == "config"
    }

    assert report["artifact_kind"] == (
        "exact_identity_candidate_upstream_config_property_audit"
    )
    assert report["generation"] == {
        "candidate_change": "module_header_LockfreeSkiplist_to_Solution_only",
        "constants_or_scope_added": False,
        "evaluator_fairness_only_config_selection": True,
        "generator": "scripts/run_minimalstdlib_skiplist_property_audit.py",
        "predicates_added": False,
        "protocol_semantics_added": False,
        "upstream_config_bytes_modified": False,
    }
    assert report["inputs"]["candidate_sha256"] == identity["tasks"][0][
        "header_rename"
    ]["candidate_sha256"]
    assert report["inputs"]["identity_candidate_sha256"] == report["inputs"][
        "candidate_sha256"
    ]
    assert report["inputs"]["source"]["sha256"] == sha256(
        PACKAGE / "upstream/tlaplus/lockfree_skiplist/LockfreeSkiplist.tla"
    )
    assert len(report["cases"]) == 5
    for case in report["cases"]:
        path = ROOT / case["config"]["path"]
        local_path = path.relative_to(PACKAGE).as_posix()
        assert case["config"]["bytes_unchanged"] is True
        assert case["config"]["sha256"] == sha256(path)
        assert case["config"]["sha256"] == config_files[local_path]
        assert case["source"]["complete_exhaustive_search"] is True
        assert case["candidate"]["complete_exhaustive_search"] is True
        assert case["source"] == case["candidate"]
        assert case["graph_and_coverage_match"] is True

    execution = report["execution"]
    assert execution["docker_image_id"] == (
        "sha256:77ca0d1d8ae814dc1f5e2331cde6915e068b1477162a7017487979a2f2b5a30a"
    )
    assert execution["network"] == "none"
    assert execution["toolchain"] == {
        "pinned": True,
        "sha256": "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88",
        "version": "1.7.4",
    }
    assert report["claims"] == {
        "calibration_acceptance": None,
        "official_pass": None,
    }


def test_skiplist_property_audit_proves_only_supported_gates() -> None:
    report = load_report()
    summary = report["summary"]
    assert summary == {
        "all_graphs_and_coverage_match": True,
        "all_source_and_candidate_runs_exhausted": True,
        "candidate_liveness_fairness_gate": "pass",
        "candidate_positive_liveness_under_source_fairness": "pass",
        "candidate_safety_gate": "pass",
        "config_count": 5,
        "configured_invariants": [
            "FullyUnlinkedSubsetRetired",
            "InterruptReentrancySafe",
            "StateConsistency",
            "TypeOK",
        ],
        "configured_temporal_properties": [
            "ActiveOpsEventuallyFinish",
            "RemoveBottomEventuallyIdle",
            "RemoveNoMarkLivelock",
        ],
        "fairness_case_count": 4,
        "fairness_discrimination": "pass_source_defined_Spec_unfair_lasso",
        "source_defined_fair_specifications": ["SpecFair", "SpecRemoveFair"],
    }
    assert [case["case_id"] for case in report["cases"]] == [
        "deadlock",
        "interrupt_reentrancy",
        "liveness",
        "remove_liveness",
        "remove_mark_livelock",
    ]
    assert {
        case["case_id"]: case["configured"]["properties"]
        for case in report["cases"]
    } == {
        "deadlock": [],
        "interrupt_reentrancy": [],
        "liveness": ["ActiveOpsEventuallyFinish"],
        "remove_liveness": ["RemoveBottomEventuallyIdle"],
        "remove_mark_livelock": ["RemoveNoMarkLivelock"],
    }

    fairness = report["fairness_cases"]
    assert len(fairness) == 4
    assert [case["candidate_verdict"] for case in fairness] == [
        "pass",
        "pass",
        "pass",
        "temporal_counterexample",
    ]
    unfair = fairness[-1]
    assert unfair["source_evidence"]["counterexample_kind"] == "lasso"
    assert unfair["candidate_evidence"]["counterexample_kind"] == "lasso"
    liveness_config = (
        PACKAGE / "upstream/tlaplus/lockfree_skiplist/LockfreeSkiplist_liveness.cfg"
    )
    derived_bytes = liveness_config.read_bytes().replace(
        b"SPECIFICATION SpecFair", b"SPECIFICATION Spec", 1
    )
    assert unfair["evaluator_config_selection"] == {
        "constants_changed": False,
        "derived_config_sha256": hashlib.sha256(derived_bytes).hexdigest(),
        "finite_scope_changed": False,
        "init_or_next_definition_changed": False,
        "invariants_changed": False,
        "is_upstream_config": False,
        "only_change": "SPECIFICATION_SpecFair_to_existing_source_Spec",
        "property_changed": False,
        "upstream_config": (
            "breadth-tasks/minimalstdlib-lockfree-skiplist-reclamation/"
            "upstream/tlaplus/lockfree_skiplist/LockfreeSkiplist_liveness.cfg"
        ),
        "upstream_config_sha256": sha256(liveness_config),
    }
