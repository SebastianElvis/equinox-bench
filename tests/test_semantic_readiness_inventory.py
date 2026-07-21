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


def test_semantic_readiness_inventory_records_only_committed_evidence() -> None:
    data = yaml.safe_load(INVENTORY.read_text(encoding="utf-8"))
    assert data["summary"] == {
        "tasks": 150,
        "by_classification": {
            "contract_mapping_available": 75,
            "bounded_config_available": 65,
            "oracle_only": 8,
            "evidence_incomplete": 2,
        },
        "semantic_blockers": {
            "missing_imported_config": 10,
            "missing_observable_interface": 103,
            "missing_finite_evaluation_dossier": 90,
            "missing_semantic_contract": 75,
        },
        "release_blockers": {
            "license_pending_private_calibration_only": 6,
        },
        "lifecycle": {
            "source_readiness": {
                "bounded_config_imported": 129,
                "oracle_only": 10,
                "runtime_verified": 11,
            },
            "simple_diagnostics": {"fail": 1, "not_run": 138, "partial": 11},
            "frontier_diagnostics": {
                "agent_error": 1,
                "not_recorded": 149,
            },
            "mechanical_binding": {
                "absent": 75,
                "exact": 7,
                "present_unvalidated": 68,
            },
            "exact_source_identity": {
                "exact_config_pass": 7,
                "legacy_pass_needs_exact_config_review": 60,
                "not_run": 83,
            },
            "calibration": {"not_started": 150},
            "replacement": {"not_needed": 137, "search_required": 13},
            "official_eligible": 0,
        },
    }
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
            "ccf-raft-model-checking",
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
        "kame-chunk-allocation",
        "kame-atomic-shared-orphan-chain",
        "kame-chunk-recycle-microscopic",
        "kame-chunk-claim-publication",
        "kame-thread-epoch-seqlock-reclamation",
        "kame-orphan-chain-adoption",
        "kame-separate-counts-orphan-chain",
        "kayadb-wal-crash-recovery",
            "lamport-bakery-model-checker",
            "lock-history-prophecy-refinement",
            "multiple-consumer-single-producer-queue",
            "mvcc-transaction-termination",
            "one-shot-primary-backup-replication",
            "parallel-misra-reachability",
            "paxos-model-checker",
            "phantom-read-copy-update-memory-safety",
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
    assert len(tcp["frontier_diagnostics"]["runs"]) == 2
    assert tcp["frontier_diagnostics"]["runs"][0]["model"] == "claude-fable-5"
    assert tcp["frontier_diagnostics"]["runs"][0]["tokens_used"] == 34736
    assert tcp["frontier_diagnostics"]["runs"][1]["termination_reason"] == (
        "token_limit"
    )
    assert tcp["frontier_diagnostics"]["runs"][1]["tokens_used"] == 267996
    assert tcp["mechanical_binding"]["state"] == "exact"
    assert tcp["exact_source_identity"]["state"] == "exact_config_pass"
    assert tcp["calibration"]["state"] == "not_started"
    assert tcp["official_score"]["eligible"] is False
