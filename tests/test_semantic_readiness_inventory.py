from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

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


def test_semantic_readiness_inventory_records_only_committed_evidence() -> None:
    data = yaml.safe_load(INVENTORY.read_text(encoding="utf-8"))
    summary = data["summary"]
    assert summary["tasks"] == 150
    assert summary["by_classification"] == {
        "contract_mapping_available": 74,
        "bounded_config_available": 70,
        "evidence_incomplete": 6,
    }
    assert summary["semantic_blockers"] == {
        "missing_observable_interface": 98,
        "missing_finite_evaluation_dossier": 95,
        "missing_semantic_contract": 76,
    }
    assert summary["release_blockers"] == {}
    lifecycle_summary = summary["lifecycle"]
    simple_summary = lifecycle_summary["simple_diagnostics"]
    assert sum(simple_summary["states"].values()) == 150
    assert sum(simple_summary["profiles"].values()) == 150
    assert simple_summary["profiles"] == {
        "generous_v1": 148,
        "mismatch": 2,
    }
    assert simple_summary["reason_codes"].get("report_missing", 0) == (
        simple_summary["profiles"].get("missing", 0)
    )
    assert all(
        sum(counts.values()) == 150
        for counts in simple_summary["gates"].values()
    )
    assert lifecycle_summary["mechanical_binding"] == {
        "absent": 76,
        "exact": 52,
        "present_unvalidated": 22,
    }
    assert lifecycle_summary["exact_source_identity"] == {
        "evaluator_infrastructure": 4,
        "exact_config_pass": 52,
        "legacy_pass_needs_exact_config_review": 9,
        "not_run": 85,
    }
    assert lifecycle_summary["source_diagnostic_disposition"] == {
        "clean": 100,
        "expected_counterexample": 6,
        "general_adapter_pending": 16,
        "high_resource_retry_pending": 16,
        "replace_source_defect": 11,
        "tool_incompatible": 1,
    }
    assert lifecycle_summary["replacement"] == {
        "not_needed": 138,
        "search_required": 12,
    }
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
    spanning = records["spanning-algorithm-checker"]["lifecycle"]
    assert spanning["mechanical_binding"]["state"] == "exact"
    assert spanning["exact_source_identity"]["state"] == "exact_config_pass"
    assert spanning["source_diagnostic_disposition"]["state"] == (
        "replace_source_defect"
    )
    assert spanning["replacement"]["state"] == "search_required"
    assert "replacement_required" in spanning["official_score"]["blockers"]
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
    assert {
        task_id
        for task_id, record in records.items()
        if record["classification"] == "contract_mapping_available"
    } == {
            "aiorwlock-current-production",
            "julia-scheduler-wakeup",
            "nbacg-failure-sensitive-atomic-commit",
            "asyncio-lock-cancel-holder-bug",
            "asyncio-lock-canceled-waiter-bug",
            "asyncio-lock-canceled-waiter-fix",
        "auxiliary-variable-lock",
        "azure-engine-reclamation-recovery",
        "azure-fabric-completion-recovery",
        "azure-bufferpool-wake-before-release-wedge",
        "azure-bufferpool-singleflight-recovery",
        "azure-cow-btree-crash-consistency",
            "bounded-blocking-queue",
            "bounded-btree-operations",
            "cf1s-one-step-crash-consensus",
        "byzantine-paxos-consensus",
            "ccf-multi-node-consistency",
        "chang-roberts-apalache-instance",
        "chang-roberts-ring-election-checker",
            "chameneos-concurrency-game",
            "cigarette-smokers-synchronization",
            "client-centric-two-phase-locking",
            "cosmos-anomalies",
        "dining-philosophers",
        "dfinity-file-based-lease",
        "dfinity-sns-swap",
        "dijkstra-mutual-exclusion",
        "ewd426-self-stabilizing-token-ring",
        "ewd840-ring-termination",
            "ewd840-apalache-instance",
            "evolv-bft-byzantine-core",
            "fortress-rollback-input-queue",
            "hazmat-secret-store-recovery",
        "kame-atomic-shared-orphan-chain",
        "kame-chunk-recycle-microscopic",
        "kame-chunk-claim-publication",
        "scalene-lock-queue-topology",
        "scalene-signal-snapshot-safety",
        "kame-orphan-chain-adoption",
        "kame-separate-counts-orphan-chain",
        "kayadb-wal-crash-recovery",
            "linux-qspinlock",
            "lamport-bakery-model-checker",
            "lock-history-prophecy-refinement",
            "multiple-consumer-single-producer-queue",
            "mvcc-transaction-termination",
            "one-shot-primary-backup-replication",
            "parallel-misra-reachability",
            "paxos-model-checker",
                "pingcap-distributed-transaction",
            "peterson-lock-refinement",
            "poison-pill-blocking-queue",
        "practical-smr-multipaxos",
        "resource-allocator-implementation",
        "reusable-thread-barrier-core",
        "single-lane-bridge-coordination",
        "spanning-tree-all-topologies",
        "spanning-algorithm-checker",
        "split-waitset-blocking-queue",
        "readers-writers-lock",
        "spanning-tree-topology",
        "synchronous-termination-abstraction",
        "synchronous-termination-apalache-instance",
            "teaching-concurrency-simple-regular",
            "tcp-connection-establishment",
            "voucher-transaction-lifecycle",
        "wasp-asynchronous-verifiable-secret-sharing",
        "wasp-bracha-reliable-broadcast",
        "vsr-revisited",
        "vsr-view-change-assume-new-view-change",
        "vsr-view-change-incremental-resend",
        "yoyo-election-all-graphs",
        "yoyo-election-without-pruning",
        "yoyo-election-with-pruning",
    }
    assert all(
        record["evidence"]["imported_oracle_root"]["present"]
        for record in records.values()
    )
    assert all(
        "source_tla_loc" not in record and "difficulty" not in record
        for record in records.values()
    )
    tcp = records["tcp-connection-establishment"]["lifecycle"]
    assert tcp["simple_diagnostics"]["state"] == "partial"
    assert tcp["simple_diagnostics"]["gates"]["action_coverage_observed"] == (
        "pass"
    )
    assert tcp["simple_diagnostics"]["gates"]["required_api"] == "pass"
    assert tcp["simple_diagnostics"]["gates"][
        "required_action_reachability"
    ] == "not_run"
    assert tcp["frontier_diagnostics"]["state"] == "agent_error"
    assert len(tcp["frontier_diagnostics"]["runs"]) == 4
    assert tcp["frontier_diagnostics"]["runs"][0]["model"] == "claude-fable-5"
    assert tcp["frontier_diagnostics"]["runs"][0]["tokens_used"] == 127761
    assert tcp["frontier_diagnostics"]["runs"][0]["status"] == (
        "infrastructure_error"
    )
    assert tcp["frontier_diagnostics"]["runs"][1]["tokens_used"] == 541064
    assert tcp["frontier_diagnostics"]["runs"][2]["tokens_used"] == 34736
    assert tcp["frontier_diagnostics"]["runs"][3]["termination_reason"] == (
        "token_limit"
    )
    assert tcp["frontier_diagnostics"]["runs"][3]["tokens_used"] == 267996
    assert tcp["mechanical_binding"]["state"] == "exact"
    assert tcp["exact_source_identity"]["state"] == "exact_config_pass"
    assert tcp["calibration"]["state"] == "not_started"
    assert tcp["official_score"]["eligible"] is False
