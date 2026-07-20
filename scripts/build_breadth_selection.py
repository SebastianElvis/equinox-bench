#!/usr/bin/env python3
"""Build and mechanically validate the artifact-first 150-slot breadth slate."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
IMPORT_DIR = ROOT / "registry" / "import-sources"
OUTPUT = ROOT / "registry" / "breadth-selection.yaml"

CATEGORY_QUOTAS = {
    "consensus_smr": 20,
    "byzantine_agreement_broadcast": 12,
    "election_membership_clocks_snapshots_termination": 20,
    "transactions_storage_replication_consistency": 22,
    "reconfiguration_topology_coordination": 16,
    "mutual_exclusion_locks": 14,
    "concurrent_data_structures": 14,
    "scheduling_work_stealing_barriers": 8,
    "memory_reclamation": 8,
    "persistent_recoverable_concurrency": 6,
    "weak_memory": 6,
    "concurrent_transactions_misc": 4,
}

CATEGORY_DOMAIN = {
    category: ("distributed" if index < 5 else "concurrent")
    for index, category in enumerate(CATEGORY_QUOTAS)
}


def load_yaml(name: str) -> dict[str, Any]:
    with (IMPORT_DIR / name).open() as handle:
        return yaml.safe_load(handle)


def examples_index() -> dict[str, dict[str, Any]]:
    data = load_yaml("tlaplus-examples.yaml")
    result: dict[str, dict[str, Any]] = {}
    for family in data["families"]:
        for root in family["roots"]:
            result[root["id"]] = {
                "inventory": "tlaplus-examples.yaml",
                "inventory_id": "tlaplus-examples-47b0e2c",
                "source_id": "tlaplus-examples",
                "repository": data["source"]["repository"],
                "revision": data["source"]["commit"],
                "inventory_root_id": root["id"],
                "executable_path": root["module_path"],
                "config_paths": [entry["path"] for entry in root["configs"]],
                "documentation_paths": [
                    entry["path"] for entry in family.get("documentation", [])
                ],
                "upstream_status": "cfg_ready",
                "family": family["family"],
            }
    return result


def industrial_index() -> dict[str, dict[str, Any]]:
    data = load_yaml("industrial-distributed.yaml")
    result: dict[str, dict[str, Any]] = {}
    for source in data["sources"]:
        for root in source["roots"]:
            result[root["id"]] = {
                "inventory": "industrial-distributed.yaml",
                "inventory_id": "industrial-distributed-2026-07-20",
                "source_id": source["id"],
                "repository": source["repository"],
                "revision": source["revision"],
                "inventory_root_id": root["id"],
                "executable_path": root["root"],
                "config_paths": root.get("configs", []),
                "documentation_paths": root.get("docs", []),
                "upstream_status": root["status"],
                "family": root["id"],
            }
    return result


def concurrency_index() -> dict[str, dict[str, Any]]:
    data = load_yaml("concurrency.yaml")
    result: dict[str, dict[str, Any]] = {}
    for source in data["sources"]:
        source_id = source["source_id"]
        for root in source["roots"]:
            result[f"{source_id}/{root['root_id']}"] = {
                "inventory": "concurrency.yaml",
                "inventory_id": data["inventory_id"],
                "source_id": source_id,
                "repository": source["repository"],
                "revision": source["commit"],
                "inventory_root_id": root["root_id"],
                "root_modules": root.get("root_modules", []),
                "config_paths": root.get("configs", []),
                "documentation_paths": root.get("docs", []),
                "upstream_status": "cfg_ready" if root.get("configs") else "config_required",
                "family": root["root_id"],
            }
    return result


def reclamation_index() -> dict[str, dict[str, Any]]:
    data = load_yaml("weak-memory-reclamation.yaml")
    result: dict[str, dict[str, Any]] = {}
    for source in data["sources"]:
        for root in source.get("roots", []):
            protocol = root.get("protocol_module")
            model = root.get("model_module")
            executable_path = (
                model["path"] if model else protocol["path"] if protocol else root["module"]
            )
            configs = root.get("configs")
            if configs is not None:
                config_paths = [entry["path"] for entry in configs]
            else:
                config_paths = [root["config"]]
            docs = source.get("docs", [])
            if isinstance(docs, dict):
                docs = [docs]
            documentation_paths = [
                entry["path"] if isinstance(entry, dict) else entry for entry in docs
            ]
            result[f"{source['source_id']}/{root['id']}"] = {
                "inventory": "weak-memory-reclamation.yaml",
                "inventory_id": data["inventory_id"],
                "source_id": source["source_id"],
                "repository": source["repository"],
                "revision": source["revision"],
                "inventory_root_id": root["id"],
                "executable_path": executable_path,
                "protocol_paths": (
                    [protocol["path"]] if protocol and protocol["path"] != executable_path else []
                ),
                "config_paths": config_paths,
                "documentation_paths": documentation_paths,
                "upstream_status": "cfg_ready",
                "artifact_maturity": source["status"],
                "authorship_status": (
                    "human_only_history_audited"
                    if source["source_id"] == "kame-pool-reclamation"
                    else "upstream_maintainer_authored"
                ),
                "maturity_evidence": source.get("maturity", {}),
                "family": source["source_id"],
                "local_verification": root.get("local_verification"),
            }
    return result


EX = examples_index()
IND = industrial_index()
CON = concurrency_index()
REC = reclamation_index()


# Exact executable roots selected from the audited inventories. Order determines
# the stable quota-slot identifier written to the output.
SELECTIONS: dict[str, list[tuple[str, str] | tuple[str, str, str, list[str]]]] = {
    "consensus_smr": [
        ("ex", "multipaxos-smr:multipaxos-mc"),
        ("ex", "paxos:mcpaxos"),
        ("ex", "simplifiedfastpaxos:fastpaxos"),
        ("ex", "diskpaxos:mc-hdisksynod"),
        ("ex", "dag-consensus:tlcsailfish2"),
        ("ind", "ccf-abstract-consensus"),
        ("ind", "ccf-raft-model-checking"),
        ("ind", "mongo-raft"),
        ("ind", "kafka-kraft-kip-853"),
        ("ind", "flexible-raft"),
        ("ind", "pull-raft"),
        ("ind", "pull-raft-variant-2"),
        ("ind", "kraft-pull-raft"),
        ("ind", "raft-and-fsync"),
        ("ind", "standard-raft"),
        ("ind", "vsr-revisited"),
        ("ind", "vsr-view-change-assume-new-view-change"),
        ("ind", "vsr-view-change-incremental-resend"),
        ("ind", "etcd-raft-model-checking"),
        ("ind", "zookeeper-zab"),
    ],
    "byzantine_agreement_broadcast": [
        ("ind", "cometbft-proposer-based-timestamp"),
        ("ind", "cometbft-light-client-accountability"),
        ("ind", "cometbft-light-client-attacks"),
        ("ind", "cometbft-light-client-detection"),
        ("ind", "cometbft-light-client-verification"),
        ("ex", "aba-asyn-byz:aba-asyn-byz"),
        ("ex", "bcastbyz:bcastbyz"),
        ("ex", "bosco:bosco"),
        ("ex", "bosco:apbosco"),
        ("ex", "byzpaxos:consensus"),
        ("ex", "byzpaxos:bpconproof"),
        ("ex", "byzpaxos:voteproof"),
    ],
    "election_membership_clocks_snapshots_termination": [
        ("ind", "kafka-consumer-group-kip-848"),
        ("ind", "zookeeper-fast-leader-election"),
        ("ind", "cometbft-light-client-supervisor"),
        ("ex", "chang-roberts:mcchangroberts"),
        ("ex", "chang-roberts:apchangroberts"),
        ("ex", "yoyo:mcyoyopruning"),
        ("ex", "yoyo:mcyoyonopruning"),
        ("ex", "yoyo:yoyoallgraphs"),
        ("ex", "detector-chan96:environmentcontroller"),
        ("ex", "echo:mcecho"),
        ("ex", "ewd687a:mcewd687a"),
        ("ex", "ewd687a:ewd687a-anim"),
        ("ex", "ewd840:ewd840"),
        ("ex", "ewd840:apewd840"),
        ("ex", "ewd840:syncterminationdetection"),
        ("ex", "ewd840:apsyncterminationdetection"),
        ("ex", "ewd840:ewd840-json"),
        ("ex", "ewd840:ewd840-anim"),
        ("ex", "ewd998:ewd998"),
        ("ex", "ewd998:asyncterminationdetection"),
    ],
    "transactions_storage_replication_consistency": [
        ("ind", "ccf-consistency-generic"),
        ("ind", "ccf-single-node-consistency"),
        ("ind", "ccf-multi-node-consistency"),
        ("ind", "mongo-raft-replication-timestamp"),
        ("ind", "mongo-range-deletions-secondary-nodes"),
        ("ind", "mongo-transactions-collection-incarnation"),
        ("ind", "mongo-transactions-move-range"),
        ("ind", "dfinity-ckbtc"),
        ("ind", "dfinity-governance-ledger"),
        ("ind", "dfinity-ledger-archive"),
        ("ind", "dfinity-sns-governance-ledger"),
        ("ind", "dfinity-sns-swap"),
        ("ind", "pingcap-distributed-transaction"),
        ("ind", "pingcap-percolator"),
        ("ind", "pingcap-resolved-ts"),
        ("ind", "kafka-replication-kraft-v3-5"),
        ("ind", "cosmos-anomalies"),
        ("ex", "acp:acp-nb-tlc"),
        ("ex", "acp:acp-sb-tlc"),
        ("ex", "transaction-commit:twophase"),
        ("ex", "transaction-commit:paxoscommit"),
        ("ex", "transaction-commit:2pcwithbtm"),
    ],
    "reconfiguration_topology_coordination": [
        ("ind", "mongo-replica-set-reconfiguration"),
        ("ind", "mongo-move-range"),
        ("ind", "mongo-raft-with-reconfiguration-legacy"),
        ("ind", "dfinity-file-based-lease"),
        ("ind", "dfinity-ii-migration"),
        ("ind", "dfinity-people-parties"),
        ("ind", "dfinity-subnet-splitting-v1"),
        ("ind", "dfinity-subnet-splitting-v2"),
        ("ind", "pingcap-raft-merge"),
        ("ind", "kafka-kraft-kip-996"),
        ("ind", "kraft-with-reconfiguration"),
        ("ind", "raft-reconfiguration-add-remove"),
        ("ind", "raft-reconfiguration-joint-consensus"),
        ("ind", "zookeeper-system-3-7"),
        ("ex", "spanningtree:spantree"),
        ("ex", "spanning:mc-spanning"),
    ],
    "mutual_exclusion_locks": [
        ("ex", "bakery-boulangerie:mcbakery"),
        ("ex", "bakery-boulangerie:mcboulanger"),
        ("ex", "dijkstra-mutex:dijkstramutex-toolbox-lspec-model-mc"),
        ("ex", "dijkstra-mutex:dijkstramutex-toolbox-safety-4-processors-mc"),
        ("ex", "lamport-mutex:mclamportmutex"),
        ("ex", "lamport-mutex:aplamportmutex"),
        ("ex", "locks-auxiliary-vars:lock"),
        ("ex", "locks-auxiliary-vars:lockhs"),
        ("ex", "locks-auxiliary-vars:peterson"),
        (
            "con",
            "aiorwlock-production/aiorwlock-current",
            "spec/aiorwlock.tla",
            ["spec/aiorwlock.cfg"],
        ),
        (
            "con",
            "linux-kernel-tla-locks/kernel-locks",
            "qrwlock.tla",
            ["qrwlock.cfg"],
        ),
        (
            "con",
            "linux-kernel-tla-locks/kernel-locks",
            "qspinlock.tla",
            ["qspinlock.cfg"],
        ),
        (
            "con",
            "linux-kernel-tla-locks/kernel-locks",
            "rqspinlock.tla",
            ["rqspinlock.cfg"],
        ),
        (
            "con",
            "linux-kernel-tla-locks/kernel-locks",
            "ticketlock.tla",
            ["ticketlock.cfg"],
        ),
    ],
    "concurrent_data_structures": [
        ("ex", "disruptor:disruptor-mpmc"),
        ("ex", "disruptor:disruptor-spmc"),
        ("ex", "disruptor:apdisruptor-mpmc"),
        ("ex", "disruptor:apdisruptor-spmc"),
        ("ex", "btree:btree"),
        ("ex", "btree:kvstore"),
        ("ex", "braf:bufferedrandomaccessfile"),
        (
            "con",
            "blocking-queue/bounded-blocking-queue",
            "BlockingQueue.tla",
            ["BlockingQueue.cfg"],
        ),
        (
            "con",
            "blocking-queue/bounded-blocking-queue",
            "BlockingQueueFair.tla",
            ["BlockingQueueFair.cfg"],
        ),
        (
            "con",
            "blocking-queue/bounded-blocking-queue",
            "BlockingQueueSplit.tla",
            ["BlockingQueueSplit.cfg"],
        ),
        (
            "con",
            "tla-prophecy/herlihy-wing-and-prophecy-queues",
            "HWQueueProphecy.tla",
            ["HWQueueProphecy.cfg"],
        ),
        (
            "con",
            "tla-prophecy/herlihy-wing-and-prophecy-queues",
            "LinearizableQueue.tla",
            ["LinearizableQueue.cfg"],
        ),
        (
            "con",
            "pgo-omnilink-concurrency/omnilink-concurrentqueue",
            "omnilink/concurrentqueue/ConcurrentQueue.tla",
            ["omnilink/concurrentqueue/MCConcurrentQueue.cfg"],
        ),
        (
            "con",
            "pgo-omnilink-concurrency/omnilink-setbench",
            "omnilink/setbench/SetBench.tla",
            ["omnilink/setbench/SetBench.cfg"],
        ),
    ],
    "scheduling_work_stealing_barriers": [
        ("ex", "barriers:barrier"),
        ("ex", "barriers:barriers"),
        ("ex", "barriers:apbarrier"),
        ("ex", "allocator:simpleallocator"),
        ("ex", "allocator:schedulingallocator"),
        ("ex", "allocator:allocatorimplementation"),
        ("ex", "allocator:allocatorrefinement"),
        (
            "con",
            "ubisoft-task-scheduler/task-scheduler-queues",
            "tla/TaskScheduler.tla",
            ["tla/TaskScheduler.cfg"],
        ),
    ],
    "memory_reclamation": [
        (
            "rec",
            "phantom-coroutines-rcu/phantom-read-copy-update-memory-safety",
        ),
        ("rec", "kame-pool-reclamation/kame-chunk-allocation"),
        ("rec", "kame-pool-reclamation/kame-chunk-claim-publication"),
        ("rec", "kame-pool-reclamation/kame-chunk-recycle-microscopic"),
        (
            "rec",
            "kame-pool-reclamation/kame-thread-epoch-seqlock-reclamation",
        ),
        ("rec", "kame-pool-reclamation/kame-orphan-chain-adoption"),
        ("rec", "kame-pool-reclamation/kame-atomic-shared-orphan-chain"),
        ("rec", "kame-pool-reclamation/kame-separate-counts-orphan-chain"),
    ],
    "persistent_recoverable_concurrency": [
        (
            "con",
            "pgo-omnilink-concurrency/omnilink-wiredtiger",
            "omnilink/wiredtiger/Storage2.tla",
            ["omnilink/wiredtiger/MCStorage2.cfg"],
        ),
    ],
    "weak_memory": [],
    "concurrent_transactions_misc": [
        (
            "con",
            "alexander-n-tla-specs/crdt-bug-fix",
            "crdt-bug/crdt/crdt.tla",
            ["crdt-bug/crdt/crdt.cfg"],
        ),
        (
            "con",
            "alexander-n-tla-specs/crdt-bug-fix",
            "crdt-bug/crdt_fixed/crdt_fixed.tla",
            ["crdt-bug/crdt_fixed/crdt_fixed.cfg"],
        ),
        ("ex", "teachingconcurrency:simple"),
        ("ex", "teachingconcurrency:simpleregular"),
    ],
}


# Thirty semantically distinct upstream versions/refinement levels. The other
# sourced roots and all unfilled slots target distinct algorithm lineages.
VERSION_SLOTS = {
    "D-CS-007",
    "D-CS-010",
    "D-CS-011",
    "D-CS-012",
    "D-CS-013",
    "D-CS-014",
    "D-CS-017",
    "D-CS-018",
    "D-BA-003",
    "D-BA-004",
    "D-BA-005",
    "D-EC-007",
    "D-EC-020",
    "D-TS-002",
    "D-TS-003",
    "D-TS-011",
    "D-TS-014",
    "D-TS-019",
    "D-TS-021",
    "D-TS-022",
    "D-RC-003",
    "D-RC-008",
    "D-RC-013",
    "D-RC-014",
    "C-ME-002",
    "C-ME-013",
    "C-CD-002",
    "C-CD-009",
    "C-CD-010",
    "C-TM-002",
}

VARIANT_OF = {
    "D-CS-007": "D-CS-015",
    "D-CS-010": "D-CS-015",
    "D-CS-011": "D-CS-015",
    "D-CS-012": "D-CS-015",
    "D-CS-013": "D-CS-015",
    "D-CS-014": "D-CS-015",
    "D-CS-017": "D-CS-016",
    "D-CS-018": "D-CS-016",
    "D-BA-003": "D-BA-002",
    "D-BA-004": "D-BA-002",
    "D-BA-005": "D-BA-002",
    "D-EC-007": "D-EC-006",
    "D-EC-020": "D-EC-019",
    "D-TS-002": "D-TS-001",
    "D-TS-003": "D-TS-001",
    "D-TS-011": "D-TS-009",
    "D-TS-014": "D-TS-013",
    "D-TS-019": "D-TS-018",
    "D-TS-021": "D-TS-020",
    "D-TS-022": "D-TS-020",
    "D-RC-003": "D-RC-001",
    "D-RC-008": "D-RC-007",
    "D-RC-013": "D-RC-011",
    "D-RC-014": "D-RC-011",
    "C-ME-002": "C-ME-001",
    "C-ME-013": "C-ME-012",
    "C-CD-002": "C-CD-001",
    "C-CD-009": "C-CD-008",
    "C-CD-010": "C-CD-008",
    "C-TM-002": "C-TM-001",
}

PREFIX = {
    "consensus_smr": "D-CS",
    "byzantine_agreement_broadcast": "D-BA",
    "election_membership_clocks_snapshots_termination": "D-EC",
    "transactions_storage_replication_consistency": "D-TS",
    "reconfiguration_topology_coordination": "D-RC",
    "mutual_exclusion_locks": "C-ME",
    "concurrent_data_structures": "C-CD",
    "scheduling_work_stealing_barriers": "C-SB",
    "memory_reclamation": "C-MR",
    "persistent_recoverable_concurrency": "C-PR",
    "weak_memory": "C-WM",
    "concurrent_transactions_misc": "C-TM",
}


def resolve(item: tuple[Any, ...]) -> dict[str, Any]:
    kind, key, *details = item
    if kind == "ex":
        return dict(EX[key])
    if kind == "ind":
        return dict(IND[key])
    if kind == "con":
        executable_path, config_paths = details
        base = dict(CON[key])
        if executable_path not in base.pop("root_modules"):
            raise ValueError(f"{executable_path} is not listed under {key}")
        base["executable_path"] = executable_path
        if not set(config_paths).issubset(base["config_paths"]):
            raise ValueError(f"configuration mismatch for {key}: {config_paths}")
        base["config_paths"] = config_paths
        return base
    if kind == "rec":
        return dict(REC[key])
    raise ValueError(kind)


def build() -> dict[str, Any]:
    slots: list[dict[str, Any]] = []
    selected_paths: set[tuple[str, str, str]] = set()
    for category, quota in CATEGORY_QUOTAS.items():
        candidates = SELECTIONS[category]
        if len(candidates) > quota:
            raise ValueError(f"{category} has {len(candidates)} candidates for quota {quota}")
        for index in range(1, quota + 1):
            slot_id = f"{PREFIX[category]}-{index:03d}"
            common = {
                "slot": slot_id,
                "domain": CATEGORY_DOMAIN[category],
                "category": category,
            }
            if index <= len(candidates):
                root = resolve(candidates[index - 1])
                unique = (
                    root["inventory"],
                    root["source_id"],
                    root["executable_path"],
                )
                if unique in selected_paths:
                    raise ValueError(f"duplicate executable root: {unique}")
                selected_paths.add(unique)
                slots.append(
                    {
                        **common,
                        "status": "selected",
                        "identity_kind": (
                            "upstream_version"
                            if slot_id in VERSION_SLOTS
                            else "lineage"
                        ),
                        **(
                            {"variant_of": VARIANT_OF[slot_id]}
                            if slot_id in VERSION_SLOTS
                            else {}
                        ),
                        **root,
                    }
                )
            else:
                slots.append(
                    {
                        **common,
                        "status": "blocked_gap",
                        "identity_kind": "lineage",
                        "gap_reason": (
                            "No concrete executable upstream TLA+/PlusCal root "
                            "for this category is present in the audited inventories."
                        ),
                        "required_follow_up": (
                            "Mine and inventory an independently maintained, "
                            "licensed upstream artifact; do not relabel another category."
                        ),
                    }
                )

    result = {
        "schema_version": "1.0",
        "generated_at": "2026-07-20",
        "purpose": (
            "Fast artifact-first breadth selection. A selected root is an import "
            "candidate, not an admitted benchmark task, until license, prose, "
            "transition-integrity, parsing, and finite-execution audits pass."
        ),
        "target": {
            "slots": 150,
            "distributed": 90,
            "concurrent": 60,
            "lineages": 120,
            "upstream_versions": 30,
            "category_quotas": CATEGORY_QUOTAS,
        },
        "selection_policy": {
            "root_rule": (
                "Every selected slot names an exact executable path already "
                "recorded by an immutable import inventory."
            ),
            "gap_rule": (
                "A quota without an inventoried root remains blocked_gap; an "
                "unsourced or cross-formalism placeholder is never called selected."
            ),
            "priority": (
                "Prefer configuration-ready, documented roots; retain canonical "
                "TLA+ Examples roots as calibration anchors."
            ),
            "identity_rule": (
                "upstream_version denotes a semantically distinct upstream "
                "version, refinement, bug/fix, or algorithmic variant—not a "
                "benchmark-authored mutation or prose paraphrase."
            ),
        },
        "summary": {},
        "slots": slots,
    }
    validate(result)
    result["summary"] = summarize(result)
    return result


def summarize(data: dict[str, Any]) -> dict[str, Any]:
    slots = data["slots"]
    return {
        "total_slots": len(slots),
        "selected_roots": sum(slot["status"] == "selected" for slot in slots),
        "blocked_gaps": sum(slot["status"] == "blocked_gap" for slot in slots),
        "by_domain": dict(Counter(slot["domain"] for slot in slots)),
        "selected_by_domain": dict(
            Counter(slot["domain"] for slot in slots if slot["status"] == "selected")
        ),
        "by_category": dict(Counter(slot["category"] for slot in slots)),
        "selected_by_category": dict(
            Counter(slot["category"] for slot in slots if slot["status"] == "selected")
        ),
        "by_identity_kind": dict(Counter(slot["identity_kind"] for slot in slots)),
        "selected_by_upstream_status": dict(
            Counter(
                slot["upstream_status"]
                for slot in slots
                if slot["status"] == "selected"
            )
        ),
        "selected_reclamation_by_maturity": dict(
            Counter(
                slot["artifact_maturity"]
                for slot in slots
                if slot["status"] == "selected"
                and slot["category"] == "memory_reclamation"
            )
        ),
    }


def validate(data: dict[str, Any]) -> None:
    slots = data["slots"]
    assert len(slots) == 150
    assert len({slot["slot"] for slot in slots}) == 150
    assert Counter(slot["domain"] for slot in slots) == {
        "distributed": 90,
        "concurrent": 60,
    }
    assert Counter(slot["category"] for slot in slots) == CATEGORY_QUOTAS
    assert Counter(slot["identity_kind"] for slot in slots) == {
        "lineage": 120,
        "upstream_version": 30,
    }
    assert set(VARIANT_OF) == VERSION_SLOTS
    by_id = {slot["slot"]: slot for slot in slots}
    for variant, base in VARIANT_OF.items():
        assert by_id[variant]["status"] == "selected"
        assert by_id[base]["status"] == "selected"
        assert by_id[base]["identity_kind"] == "lineage"
        assert by_id[variant]["domain"] == by_id[base]["domain"]
    assert {slot["status"] for slot in slots} <= {"selected", "blocked_gap"}
    reclamation = [
        slot
        for slot in slots
        if slot["status"] == "selected" and slot["category"] == "memory_reclamation"
    ]
    assert Counter(slot["artifact_maturity"] for slot in reclamation) == {
        "mature_ready": 1,
        "provisional_recent": 7,
    }
    assert sum(
        slot["authorship_status"] == "human_only_history_audited"
        for slot in reclamation
    ) == 7
    for slot in slots:
        if slot["status"] == "selected":
            for required in (
                "inventory",
                "inventory_id",
                "source_id",
                "inventory_root_id",
                "repository",
                "revision",
                "executable_path",
            ):
                assert slot.get(required), (slot["slot"], required)
        else:
            assert "inventory" not in slot
            assert slot["identity_kind"] == "lineage"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check",
        action="store_true",
        help="validate that the checked-in selection equals the generated selection",
    )
    args = parser.parse_args()
    data = build()
    rendered = yaml.safe_dump(data, sort_keys=False, width=100, allow_unicode=True)
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text() != rendered:
            raise SystemExit(f"{OUTPUT} is stale; run {Path(__file__).name}")
    else:
        OUTPUT.write_text(rendered)
    print(yaml.safe_dump(data["summary"], sort_keys=False).strip())


if __name__ == "__main__":
    main()
