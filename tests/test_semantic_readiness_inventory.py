from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_semantic_readiness_inventory.py"
INVENTORY = ROOT / "registry" / "semantic-readiness.yaml"
DECISIONS = ROOT / "registry" / "calibration-decisions.yaml"


def _builder_module():
    spec = importlib.util.spec_from_file_location(
        "build_semantic_readiness_inventory", SCRIPT
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_semantic_readiness_inventory_is_exact_deterministic_output() -> None:
    module = _builder_module()
    rendered = module.render_inventory(module.build_inventory())
    assert INVENTORY.read_text(encoding="utf-8") == rendered
    subprocess.run(
        ["uv", "run", "python", str(SCRIPT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_calibration_policy_requires_protocol_mutant_discrimination() -> None:
    module = _builder_module()
    decisions = yaml.safe_load(DECISIONS.read_text(encoding="utf-8"))

    assert "protocol_mutant_discrimination" in module.CALIBRATION_CHECKS
    assert decisions["required_checks"] == list(module.CALIBRATION_CHECKS)


def test_simple_report_selection_prefers_package_local_evidence() -> None:
    module = _builder_module()
    historical = {
        "payload": {"task_id": "sample"},
        "report": {"path": "registry/simple-evaluator-sample-v1.json"},
    }
    current = {
        "payload": {"task_id": "sample"},
        "report": {"path": "tasks/sample/source-smoke.json"},
    }

    assert module._select_simple_report("sample", [current, historical]) is current


def test_task_local_identity_report_requires_exact_matching_task(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _builder_module()
    path = "tasks/sample/exact-source-identity.json"
    payload = {
        "diagnostic_only": True,
        "official_pass": None,
        "execution": {"audited_exact_config_semantics": True},
        "tasks": [
            {
                "task_id": "sample",
                "classification": "pass",
                "semantic_pass": True,
                "semantic_equivalence_assessed": True,
                "directions": {
                    "oracle_behavior_in_candidate": {"verdict": "pass"},
                    "candidate_behavior_in_oracle": {"verdict": "pass"},
                },
            }
        ],
    }
    monkeypatch.setattr(
        module,
        "_git_head_blob",
        lambda _root, requested: json.dumps(payload).encode()
        if requested == path
        else b"",
    )

    reports = module._identity_reports({path})
    assert reports["sample"][0]["exact_config_semantics"] is True

    payload["execution"]["audited_exact_config_semantics"] = False
    with pytest.raises(ValueError, match="invalid task-local exact identity"):
        module._identity_reports({path})

    payload["execution"]["audited_exact_config_semantics"] = True
    payload["tasks"][0]["task_id"] = "other"
    with pytest.raises(ValueError, match="invalid task-local exact identity"):
        module._identity_reports({path})


def test_simple_outcome_keeps_profile_mismatch_diagnostic_only() -> None:
    module = _builder_module()
    payload = {
        "kind": "upstream_artifact_smoke_diagnostic",
        "diagnostic_only": True,
        "official_pass": None,
        "artifact_validation": {"valid": True},
        "toolchain": {
            "pinned": True,
            "version": "1.7.4",
            "sha256": module.TLAPLUS_TOOLS_SHA256,
        },
        "limits": {
            "tlc_timeout_seconds_per_config": 120,
            "workers": 1,
            "max_heap_mb": None,
        },
        "sany": {"passed": True, "timed_out": False},
        "tlc": [{"passed": True, "timed_out": False}],
        "gates": {
            "package": True,
            "sany": True,
            "original_tlc": True,
            "basic_non_vacuity": True,
            "action_coverage_observed": True,
            "required_api": None,
            "required_action_reachability": None,
        },
    }

    outcome = module._simple_diagnostic_outcome(payload)
    assert outcome["state"] == "partial"
    assert outcome["profile"]["state"] == "mismatch"
    assert outcome["reason_codes"] == [
        "profile_mismatch",
        "required_action_reachability_not_run",
        "required_api_unavailable",
    ]


def test_isolated_action_reachability_failure_is_not_a_source_defect() -> None:
    module = _builder_module()
    outcome = {
        "state": "fail",
        "reason_codes": ["required_action_reachability_failed"],
    }

    assert module._needs_source_disposition(outcome) is False

    outcome["reason_codes"].append("tlc_timeout")
    assert module._needs_source_disposition(outcome) is True


def test_calibration_decisions_fail_closed() -> None:
    module = _builder_module()
    evidence_path = "docs/PLAN.md"
    evidence = {
        "path": evidence_path,
        "sha256": module._sha256_bytes(
            module._git_head_blob(ROOT, evidence_path)
        ),
    }
    checks = {
        name: {"passed": True, "evidence": [evidence]}
        for name in module.CALIBRATION_CHECKS
    }
    payload = yaml.safe_load(DECISIONS.read_text(encoding="utf-8"))
    payload["decisions"] = [
        {
            "task_id": "sample",
            "decision": "accepted",
            "decided_at": "2026-07-22",
            "reviewers": ["reviewer-a", "reviewer-b"],
            "reason": "all required checks passed",
            "checks": checks,
        }
    ]
    accepted = module._validated_calibration_decisions(
        payload,
        head_paths={evidence_path},
        corpus_task_ids={"sample"},
    )
    assert accepted["sample"]["decision"] == "accepted"

    checks["required_action_reachability"]["passed"] = False
    with pytest.raises(ValueError, match="accepted calibration has a failed check"):
        module._validated_calibration_decisions(
            payload,
            head_paths={evidence_path},
            corpus_task_ids={"sample"},
        )


def test_semantic_readiness_inventory_covers_unified_corpus() -> None:
    data = yaml.safe_load(INVENTORY.read_text(encoding="utf-8"))
    summary = data["summary"]
    records = {record["task_id"]: record for record in data["tasks"]}

    assert summary["tasks"] == 207
    assert summary["scored_tasks"] == 150
    assert summary["release_ready"] == 0
    assert summary["by_split"] == {
        "dev": 4,
        "private": 3,
        "unassigned": 200,
    }
    assert len(records) == 207
    assert sum(record["scored"] for record in records.values()) == 150
    assert sum(summary["by_classification"].values()) == 207
    assert all(
        sum(counts.values()) == 207
        for counts in summary["lifecycle"]["simple_diagnostics"]["gates"].values()
    )
    assert all(
        record["evidence"]["imported_oracle_root"]["present"]
        for record in records.values()
    )
    assert all(record["release_ready"] is False for record in records.values())

    assert records["chang-roberts-election"]["split"] == "dev"
    assert records["priority-message-resource-pool"]["split"] == "private"
    assert records["abstract-thread-barrier"]["split"] == "unassigned"
