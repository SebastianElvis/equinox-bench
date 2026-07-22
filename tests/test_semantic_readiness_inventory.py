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
    decisions = yaml.safe_load(
        (ROOT / "registry" / "calibration-decisions.yaml").read_text(
            encoding="utf-8"
        )
    )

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
        "report": {"path": "breadth-tasks/sample/source-smoke.json"},
    }

    assert module._select_simple_report("sample", [current, historical]) is current


def test_task_local_identity_report_requires_exact_matching_task(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _builder_module()
    path = "breadth-tasks/sample/exact-source-identity.json"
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
    payload = {
        "schema_version": "1.0",
        "required_checks": list(module.CALIBRATION_CHECKS),
        "decisions": [
            {
                "task_id": "sample",
                "decision": "accepted",
                "decided_at": "2026-07-22",
                "reviewers": ["reviewer-a", "reviewer-b"],
                "reason": "all required checks passed",
                "checks": checks,
            }
        ],
    }
    accepted = module._validated_calibration_decisions(
        payload,
        head_paths={evidence_path},
        selected_task_ids={"sample"},
    )
    assert accepted["sample"]["decision"] == "accepted"

    checks["required_action_reachability"]["passed"] = False
    with pytest.raises(ValueError, match="accepted calibration has a failed check"):
        module._validated_calibration_decisions(
            payload,
            head_paths={evidence_path},
            selected_task_ids={"sample"},
        )


def test_semantic_readiness_inventory_records_only_committed_evidence() -> None:
    data = yaml.safe_load(INVENTORY.read_text(encoding="utf-8"))
    summary = data["summary"]
    assert summary["tasks"] == 150
    assert summary["by_classification"] == {
        "contract_mapping_available": 97,
        "bounded_config_available": 48,
        "evidence_incomplete": 5,
    }
    assert summary["semantic_blockers"] == {
        "missing_observable_interface": 87,
        "missing_finite_evaluation_dossier": 71,
        "missing_semantic_contract": 53,
    }
    assert summary["release_blockers"] == {}
    lifecycle_summary = summary["lifecycle"]
    simple_summary = lifecycle_summary["simple_diagnostics"]
    assert sum(simple_summary["states"].values()) == 150
    assert sum(simple_summary["profiles"].values()) == 150
    assert simple_summary["profiles"] == {
        "generous_v1": 147,
        "mismatch": 2,
        "missing": 1,
    }
    assert simple_summary["reason_codes"].get("report_missing", 0) == (
        simple_summary["profiles"].get("missing", 0)
    )
    assert all(
        sum(counts.values()) == 150
        for counts in simple_summary["gates"].values()
    )
    assert lifecycle_summary["mechanical_binding"] == {
        "absent": 53,
        "exact": 86,
        "present_unvalidated": 11,
    }
    assert lifecycle_summary["exact_source_identity"] == {
        "evaluator_infrastructure": 5,
        "exact_config_pass": 86,
        "not_run": 59,
    }
    assert lifecycle_summary["source_diagnostic_disposition"] == {
        "clean": 111,
        "expected_counterexample": 7,
        "general_adapter_pending": 16,
        "high_resource_retry_pending": 16,
    }
    assert lifecycle_summary["replacement"] == {
        "not_needed": 149,
        "search_required": 1,
    }

    tasks = {task["task_id"]: task for task in data["tasks"]}
    final_replacements = {
        "byzantine-paxos-vote-proof": (
            "a48b7928efb3410f88886eee5e40c0015e14c310abf8af062b4e1813f1336196",
            6962,
        ),
        "cactus-double-buffer": (
            "06cbe83ed05eccbc961f2ba52b112d0c725fba7cc1de47bf32f3681234e3d3ce",
            4904,
        ),
        "ccf-single-node-consistency": (
            "99e8f2a41b4539e5871fb783e0412d3e81128a7a6e1af5270d86ee1a0b3feafb",
            63449,
        ),
        "tlaplus-nano-blockchain-small": (
            "556a5bf06f5818b5c92cca6a1eb04e67fe76540355e4a126bee1ac068b6f7f2b",
            3003,
        ),
        "turso-sqlite-wal-transactions": (
            "60d84baf818f4a14d6ac698b4bb52d0520df181f39c516b0ee03e64dd1c83ebe",
            1750336,
        ),
    }
    for task_id, (report_sha256, distinct_states) in final_replacements.items():
        task = tasks[task_id]
        lifecycle = task["lifecycle"]
        assert lifecycle["mechanical_binding"]["state"] == "exact"
        identity = lifecycle["exact_source_identity"]
        assert identity["state"] == "exact_config_pass"
        assert identity["report"] == {
            "path": f"breadth-tasks/{task_id}/exact-source-identity.json",
            "sha256": report_sha256,
        }
        assert {
            direction: result["verdict"]
            for direction, result in identity["directions"].items()
        } == {
            "candidate_behavior_in_oracle": "pass",
            "oracle_behavior_in_candidate": "pass",
        }
        assert {
            result["distinct_states"]
            for result in identity["directions"].values()
        } == {distinct_states}
    assert lifecycle_summary["official_eligible"] == 0
    records = {record["task_id"]: record for record in data["tasks"]}
    assert len(records) == 150
    aiorwlock = records["aiorwlock-current-production"]["lifecycle"]
    assert aiorwlock["mechanical_binding"]["state"] == "exact"
    assert aiorwlock["exact_source_identity"]["state"] == "exact_config_pass"
    auxiliary = records["auxiliary-variable-lock"]["lifecycle"]
    assert auxiliary["mechanical_binding"]["state"] == "exact"
    assert auxiliary["exact_source_identity"]["state"] == "exact_config_pass"
    smokers = records["cigarette-smokers-synchronization"]["lifecycle"]
    assert smokers["mechanical_binding"]["state"] == "exact"
    assert smokers["exact_source_identity"]["state"] == "exact_config_pass"
    armonik = records["armonik-task-processing-1"]["lifecycle"]
    assert armonik["mechanical_binding"]["state"] == "exact"
    assert armonik["exact_source_identity"]["state"] == "exact_config_pass"
    assert armonik["calibration"]["state"] == "not_started"
    assert armonik["official_score"]["eligible"] is False
    assert "calibration_not_accepted" in armonik["official_score"]["blockers"]
    replacement_ids = {
        "byzantine-paxos-vote-proof",
        "cactus-double-buffer",
        "ccf-single-node-consistency",
        "tlaplus-nano-blockchain-small",
        "turso-sqlite-wal-transactions",
    }
    retired_ids = {
        "ewd426-self-stabilizing-token-ring",
        "spanning-algorithm-checker",
        "vsr-revisited",
        "vsr-view-change-assume-new-view-change",
        "vsr-view-change-incremental-resend",
    }
    assert replacement_ids <= records.keys()
    assert retired_ids.isdisjoint(records)
    assert {
        task_id: {
            "source_readiness": records[task_id]["lifecycle"][
                "source_readiness"
            ]["state"],
            "simple_diagnostics": records[task_id]["lifecycle"][
                "simple_diagnostics"
            ]["state"],
            "source_diagnostic_disposition": records[task_id]["lifecycle"][
                "source_diagnostic_disposition"
            ]["state"],
            "mechanical_binding": records[task_id]["lifecycle"][
                "mechanical_binding"
            ]["state"],
            "exact_source_identity": records[task_id]["lifecycle"][
                "exact_source_identity"
            ]["state"],
            "replacement": records[task_id]["lifecycle"]["replacement"][
                "state"
            ],
        }
        for task_id in replacement_ids
    } == {
        "byzantine-paxos-vote-proof": {
            "source_readiness": "runtime_verified",
            "simple_diagnostics": "fail",
            "source_diagnostic_disposition": "clean",
            "mechanical_binding": "exact",
            "exact_source_identity": "exact_config_pass",
            "replacement": "not_needed",
        },
        "cactus-double-buffer": {
            "source_readiness": "runtime_verified",
            "simple_diagnostics": "pass",
            "source_diagnostic_disposition": "clean",
            "mechanical_binding": "exact",
            "exact_source_identity": "exact_config_pass",
            "replacement": "not_needed",
        },
        "ccf-single-node-consistency": {
            "source_readiness": "bounded_config_imported",
            "simple_diagnostics": "fail",
            "source_diagnostic_disposition": "expected_counterexample",
            "mechanical_binding": "exact",
            "exact_source_identity": "exact_config_pass",
            "replacement": "not_needed",
        },
        "tlaplus-nano-blockchain-small": {
            "source_readiness": "runtime_verified",
            "simple_diagnostics": "pass",
            "source_diagnostic_disposition": "clean",
            "mechanical_binding": "exact",
            "exact_source_identity": "exact_config_pass",
            "replacement": "not_needed",
        },
        "turso-sqlite-wal-transactions": {
            "source_readiness": "runtime_verified",
            "simple_diagnostics": "pass",
            "source_diagnostic_disposition": "clean",
            "mechanical_binding": "exact",
            "exact_source_identity": "exact_config_pass",
            "replacement": "not_needed",
        },
    }
    primary_backup = records["one-shot-primary-backup-replication"][
        "lifecycle"
    ]
    assert primary_backup["exact_source_identity"]["state"] == (
        "exact_config_pass"
    )
    assert primary_backup["exact_source_identity"]["error_code"] is None
    assert primary_backup["mechanical_binding"]["state"] == "exact"
    for task_id in {
        "client-centric-two-phase-locking",
        "mvcc-transaction-termination",
    }:
        lifecycle = records[task_id]["lifecycle"]
        assert lifecycle["mechanical_binding"]["state"] == "exact"
        assert lifecycle["exact_source_identity"]["state"] == (
            "exact_config_pass"
        )
    for task_id in {
        "mpmc-condition-variable-queue",
        "client-centric-two-phase-locking",
        "mvcc-transaction-termination",
    }:
        assert records[task_id]["lifecycle"]["source_readiness"]["state"] == (
            "runtime_verified"
        )
        assert records[task_id]["lifecycle"]["simple_diagnostics"]["state"] == (
            "partial"
        )
    asyncio_bug = records["asyncio-lock-cancel-holder-bug"]["lifecycle"]
    assert asyncio_bug["simple_diagnostics"]["state"] == "fail"
    assert asyncio_bug["simple_diagnostics"]["gates"]["required_api"] == "pass"
    assert asyncio_bug["simple_diagnostics"]["gates"]["package"] == "pass"
    assert asyncio_bug["simple_diagnostics"]["gates"]["sany"] == "pass"
    assert asyncio_bug["simple_diagnostics"]["gates"]["original_tlc"] == "fail"
    contract_tasks = {
        task_id
        for task_id, record in records.items()
        if record["classification"] == "contract_mapping_available"
    }
    assert len(contract_tasks) == 97
    assert {
        "mongodb-range-deletion-secondary-safety",
        "minimalstdlib-lockfree-skiplist-reclamation",
        "mpmc-condition-variable-queue",
        "nonblocking-atomic-commit",
        "one-shot-chain-replication",
        "pduarte-refined-gossip",
        "pduarte-vector-clocks",
        "scalecube-static-lease-election",
        "safeatomic-checksum-sidecar",
        "safeatomic-atomic-visibility",
        "resource-allocator-refinement",
        "scheduling-resource-allocator",
        "simple-resource-allocator",
        "venice-leapfrog-divergence-detection",
        "zcash-pre-ai-block-synchronization",
        "wasp-consensus-journal-recovery",
        "write-through-cache-refinement",
    } <= contract_tasks
    assert all(
        record["evidence"]["imported_oracle_root"]["present"]
        for record in records.values()
    )
    assert all(
        "source_tla_loc" not in record and "difficulty" not in record
        for record in records.values()
    )
    tcp = records["tcp-connection-establishment"]["lifecycle"]
    assert tcp["simple_diagnostics"]["state"] == "pass"
    assert tcp["simple_diagnostics"]["gates"]["action_coverage_observed"] == (
        "pass"
    )
    assert tcp["simple_diagnostics"]["gates"]["required_api"] == "pass"
    assert tcp["simple_diagnostics"]["gates"][
        "required_action_reachability"
    ] == "pass"
    assert tcp["frontier_diagnostics"]["state"] == "agent_error"
    assert len(tcp["frontier_diagnostics"]["runs"]) == 5
    assert tcp["frontier_diagnostics"]["runs"][0]["model"] == "claude-fable-5"
    assert tcp["frontier_diagnostics"]["runs"][0]["tokens_used"] == 127761
    assert tcp["frontier_diagnostics"]["runs"][0]["status"] == (
        "infrastructure_error"
    )
    assert tcp["frontier_diagnostics"]["runs"][1]["tokens_used"] == 541064
    assert tcp["frontier_diagnostics"]["runs"][2]["tokens_used"] == 2044376
    assert tcp["frontier_diagnostics"]["runs"][2]["status"] == "completed"
    assert tcp["frontier_diagnostics"]["runs"][3]["tokens_used"] == 34736
    assert tcp["frontier_diagnostics"]["runs"][4]["termination_reason"] == (
        "token_limit"
    )
    assert tcp["frontier_diagnostics"]["runs"][4]["tokens_used"] == 267996
    assert tcp["mechanical_binding"]["state"] == "exact"
    assert tcp["exact_source_identity"]["state"] == "exact_config_pass"
    assert tcp["calibration"]["state"] == "not_started"
    assert tcp["official_score"]["eligible"] is False
