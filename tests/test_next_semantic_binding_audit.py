import subprocess
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry" / "next-semantic-binding-audit.yaml"


def test_next_semantic_binding_audit_is_current_and_complete() -> None:
    subprocess.run(
        [sys.executable, "scripts/build_next_semantic_binding_audit.py", "--check"],
        cwd=ROOT,
        check=True,
    )
    report = yaml.safe_load(REPORT.read_text(encoding="utf-8"))
    assert report["policy"]["upstream_only"] is True
    assert report["policy"]["handwritten_transition_systems"] is False
    assert report["summary"] == {
        "tasks_without_contract": 56,
        "by_domain": {
            "concurrent": 11,
            "distributed": 45,
        },
        "by_group": {
            "align_prompt_then_exact_direct_root": 2,
            "config_binding_adapter_gap": 3,
            "operator_resolution_adapter_gap": 5,
            "retry_exact_configured_alias": 16,
            "retry_exact_direct_root": 30,
        },
    }
    tasks = report["tasks"]
    assert len(tasks) == len({task["task_id"] for task in tasks}) == 56
    assert sum(report["summary"]["by_group"].values()) == 56


def test_recommended_batches_and_promoted_tasks_are_exact() -> None:
    report = yaml.safe_load(REPORT.read_text(encoding="utf-8"))
    tasks = {task["task_id"]: task for task in report["tasks"]}
    assert [
        (batch["name"], batch["count"], batch["task_ids"])
        for batch in report["recommended_batches"]
    ] == [
        (
            "prompt_alignment_then_exact_direct_probe",
            0,
            [],
        ),
        ("operator_resolution_preflight", 0, []),
        (
            "config_binding_adapter_audit",
            3,
            [
                "two-phase-commit-btm",
                "kafka-kraft-kip-853",
                "kafka-kraft-kip-996",
            ],
        ),
        (
            "exact_large_state_retries",
            46,
            [
                "asynchronous-termination-abstraction",
                "asynchronous-byzantine-agreement",
                "poison-apple-blocking-queue",
                "armonik-task-processing-1",
                "disruptor-spmc",
                "scalecube-self-electing-quorum",
                "safra-asynchronous-termination",
                "bosco-one-step-core",
                "disruptor-mpmc",
                "alexander-dual-writes-vector-clock",
                "serverbox-mcsp-queue",
                "bully-leader-election",
                "lock-based-linked-list-queue",
                "peter-zeller-reliable-broadcast",
                "pingcap-percolator",
                "cartesi-preemptive-batch-recovery",
                "unreliable-failure-detector",
                "cartesi-optimistic-batch-recovery",
                "pingcap-collapse-rollbacks",
                "pingcap-raft-merge",
                "dfinity-people-parties",
                "flexible-raft",
                "raft-and-fsync",
                "pull-raft",
                "pull-raft-variant-2",
                "dfinity-ii-migration",
                "authenticated-byzantine-broadcast",
                "bookkeeper-ledger-recovery",
                "bengal-stm-scheduler",
                "byzantine-paxos-consistency-proof",
                "snapshot-isolation-key-value-store",
                "lamport-fast-mutual-exclusion",
                "disk-paxos-hdisk-synod",
                "saswap-succinct-atomic-swap",
                "boulangerie-model-checker",
                "pingcap-resolved-ts",
                "dfinity-governance-ledger",
                "ccf-abstract-consensus",
                "bosco-byzantine-consensus",
                "dijkstra-mutex-four-processors",
                "ringmaster-checkpoint-coordination",
                "lamport-clocked-mutual-exclusion",
                "ewd687a-diffusing-termination",
                "one-communication-step-consensus",
                "simplified-fast-paxos",
                "unodb-olc-upsert-erase",
            ],
        ),
    ]
    for task_id in ["dfinity-file-based-lease", "dfinity-sns-swap"]:
        assert task_id not in tasks
        assert (ROOT / "breadth-tasks" / task_id / "semantic-contract.yaml").is_file()
