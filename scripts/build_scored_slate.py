#!/usr/bin/env python3
"""Build the exact 150-package intake/calibration scored slate."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.intake import UpstreamFileRole, TaskSpec  # noqa: E402
from tla_agent_bench.io import load_model  # noqa: E402


OUTPUT = ROOT / "registry" / "scored-slate.yaml"
GENERATED_AT = "2026-07-21"
EXPECTED_PACKAGE_COUNT = 207
EXPECTED_SELECTION_COUNT = 201
EXPECTED_SCORED_COUNT = 150
EXPECTED_PROVISIONAL_LICENSE_COUNT = 0
HARD_PILOT_SIZE = 24
TOP_METRIC_COUNT = 8
PROVISIONAL_LICENSE = "license_pending_private_calibration_only"
RESERVE_IDS = (
    "armonik-object-processing-1",
    "armonik-object-processing-2",
    "armonik-object-processing-3",
    "armonik-session-processing-1",
)
MATURE_OUTSIDE_SELECTION = frozenset(
    {
        "chang-roberts-election",
        "readers-writers-fifo",
        "transaction-commit",
        "priority-message-resource-pool",
        "ring-credit-termination",
        "sequence-ring-multicast",
    }
)
REPLACEMENTS = {
    "abstract-thread-barrier": "julia-scheduler-wakeup",
    "nonblocking-atomic-commit-state-model": (
        "nbacg-failure-sensitive-atomic-commit"
    ),
    "zookeeper-system-3-7": "sdp-zero-trust-access-protocol",
    "zookeeper-zab": "cf1s-one-step-crash-consensus",
    "cometbft-light-client-accountability": "evolv-bft-byzantine-core",
    "cometbft-light-client-attacks": (
        "wasp-asynchronous-verifiable-secret-sharing"
    ),
    "cometbft-light-client-detection": "wasp-bracha-reliable-broadcast",
    "ccf-consistency-generic": "one-shot-primary-backup-replication",
    "btree-key-value-store-core": "fortress-rollback-input-queue",
    "distributed-spanning-tree": "tcp-connection-establishment",
    "herlihy-wing-prophecy-queue": "mpmc-condition-variable-queue",
    "dfinity-ledger-archive": "mvcc-transaction-termination",
    "two-phase-commit-protocol": "client-centric-two-phase-locking",
    "paxos-commit-protocol": "saswap-succinct-atomic-swap",
    "dijkstra-mutex-four-processors": (
        "phantom-read-copy-update-memory-safety"
    ),
    "zookeeper-fast-leader-election": "alexander-dual-writes-vector-clock",
    "alpha-memory-load-store": "safeatomic-atomic-visibility",
    "alpha-memory-barrier": "safeatomic-checksum-sidecar",
    "alpha-memory-llsc": "armonik-task-processing-1",
    "alpha-memory-llsc-barrier": "simple-resource-allocator",
    "alpha-memory-full": "scheduling-resource-allocator",
    "wildfire-cache-coherence": "resource-allocator-refinement",
    "cometbft-light-client-verification": "peter-zeller-reliable-broadcast",
    "cometbft-proposer-based-timestamp": "one-shot-chain-replication",
    "crash-fault-folklore-broadcast": "wasp-consensus-journal-recovery",
    "cometbft-light-client-supervisor": "bully-leader-election",
    "ccf-raft-model-checking": "spire-single-value-safety",
    "etcd-raft-model-checking": "spanning-privilege-multivalue-safety",
    "disruptor-mpmc-apalache": "linux-qspinlock",
    "disruptor-spmc-apalache": "serverbox-mcsp-queue",
    "kame-chunk-allocation": "unodb-olc-upsert-erase",
    "kame-thread-epoch-seqlock-reclamation": "bengal-stm-scheduler",
    "dijkstra-scholten-termination-checker": "serverbox-task-scheduler",
    "ewd840-json-trace-export": "scalene-lock-queue-topology",
    "kafka-consumer-group-kip-848": "scalene-signal-snapshot-safety",
    "dfinity-ckbtc": "mongodb-range-deletion-secondary-safety",
    "dfinity-subnet-splitting-v1": "pduarte-vector-clocks",
    "dfinity-subnet-splitting-v2": "pduarte-refined-gossip",
    "kafka-replication-kraft-v3-5": "zcash-pre-ai-block-synchronization",
    "kraft-pull-raft": "venice-leapfrog-divergence-detection",
    "kraft-with-reconfiguration": "scalecube-self-electing-quorum",
    "raft-reconfiguration-add-remove": "scalecube-static-lease-election",
    "ewd426-self-stabilizing-token-ring": "cactus-double-buffer",
    "spanning-algorithm-checker": "tlaplus-nano-blockchain-small",
    "vsr-revisited": "byzantine-paxos-vote-proof",
    "vsr-view-change-assume-new-view-change": "ccf-single-node-consistency",
    "vsr-view-change-incremental-resend": "turso-sqlite-wal-transactions",
}
RETIRED_REPLACED_IDS = tuple(sorted(REPLACEMENTS))
SOURCE_READY_ANCHORS = (
    "byzantine-paxos-vote-proof",
    "cactus-double-buffer",
    "ccf-single-node-consistency",
    "tlaplus-nano-blockchain-small",
    "turso-sqlite-wal-transactions",
)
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
TARGET_DOMAINS = {"distributed": 90, "concurrent": 60}
_WORD = re.compile(r"[A-Za-z0-9_]+")
_LIST_ITEM = re.compile(r"(?m)^\s*(?:[-*]|\d+\.)\s+")
_HEADING = re.compile(r"(?m)^#{1,6}\s+")


def committed_manifest_paths(root: Path = ROOT) -> list[Path]:
    """Return only manifests tracked by Git, excluding dirty-tree additions."""

    result = subprocess.run(
        ["git", "ls-files", "tasks/*/task.yaml"],
        cwd=root,
        text=True,
        capture_output=True,
        check=True,
    )
    return [root / line for line in sorted(result.stdout.splitlines()) if line]


def _primary_tla_paths(task: TaskSpec, manifest: Path) -> list[Path]:
    roles = {UpstreamFileRole.ROOT, UpstreamFileRole.DEPENDENCY}
    paths = [
        manifest.parent / item.local_path
        for item in task.local_files
        if item.source_id == "primary"
        and item.role in roles
        and item.local_path.endswith(".tla")
    ]
    if not paths:
        raise ValueError(f"{task.task_id}: no imported primary TLA+ source files")
    return sorted(paths)


def _metrics(task: TaskSpec, manifest: Path) -> dict[str, Any]:
    if task.source is None:
        raise ValueError(f"{task.task_id}: scored candidate lacks source provenance")
    prompt_path = manifest.parent / task.prompt_path
    prompt = prompt_path.read_text(encoding="utf-8")
    tla_paths = _primary_tla_paths(task, manifest)
    root_matches = [
        manifest.parent / item.local_path
        for item in task.local_files
        if item.source_id == "primary"
        and item.role == UpstreamFileRole.ROOT
        and item.upstream_path == task.source.root
    ]
    if len(root_matches) != 1:
        raise ValueError(f"{task.task_id}: expected exactly one imported root")
    root_loc = len(root_matches[0].read_text(encoding="utf-8").splitlines())
    source_loc = sum(
        len(path.read_text(encoding="utf-8").splitlines()) for path in tla_paths
    )
    word_count = len(_WORD.findall(prompt))
    list_items = len(_LIST_ITEM.findall(prompt))
    headings = len(_HEADING.findall(prompt))
    return {
        "task_id": task.task_id,
        "source_root": task.source.root,
        "root_tla_loc": root_loc,
        "source_tla_loc": source_loc,
        "prompt_word_count": word_count,
        "prompt_list_items": list_items,
        "prompt_headings": headings,
        "prompt_complexity_score": word_count + (12 * list_items) + (8 * headings),
    }


def _rank_map(
    metrics: list[dict[str, Any]], field: str
) -> tuple[dict[str, int], list[str]]:
    ordered = sorted(metrics, key=lambda item: (-item[field], item["task_id"]))
    return (
        {item["task_id"]: index for index, item in enumerate(ordered, start=1)},
        [item["task_id"] for item in ordered],
    )


def build_hard_pilot(metrics: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {item["task_id"]: item for item in metrics}
    missing_anchors = sorted(set(SOURCE_READY_ANCHORS).difference(by_id))
    if missing_anchors:
        raise ValueError(
            "missing source-ready anchors: " + ", ".join(missing_anchors)
        )

    loc_rank, loc_order = _rank_map(metrics, "source_tla_loc")
    prompt_rank, prompt_order = _rank_map(metrics, "prompt_complexity_score")
    mandatory = (
        set(SOURCE_READY_ANCHORS)
        | set(loc_order[:TOP_METRIC_COUNT])
        | set(prompt_order[:TOP_METRIC_COUNT])
    )
    combined_order = sorted(
        metrics,
        key=lambda item: (
            loc_rank[item["task_id"]] + prompt_rank[item["task_id"]],
            loc_rank[item["task_id"]],
            prompt_rank[item["task_id"]],
            item["task_id"],
        ),
    )
    selected = set(mandatory)
    for item in combined_order:
        if len(selected) >= HARD_PILOT_SIZE:
            break
        selected.add(item["task_id"])
    if len(selected) != HARD_PILOT_SIZE:
        raise ValueError("hard-pilot selection did not reach its fixed size")

    ordered_selected = [item for item in combined_order if item["task_id"] in selected]
    records: list[dict[str, Any]] = []
    for pilot_rank, item in enumerate(ordered_selected, start=1):
        task_id = item["task_id"]
        reasons: list[str] = []
        if task_id in SOURCE_READY_ANCHORS:
            reasons.append("source_ready_anchor")
        if task_id in loc_order[:TOP_METRIC_COUNT]:
            reasons.append("top_8_source_tla_loc")
        if task_id in prompt_order[:TOP_METRIC_COUNT]:
            reasons.append("top_8_prompt_complexity")
        if not reasons:
            reasons.append("combined_rank_fill")
        records.append(
            {
                "pilot_rank": pilot_rank,
                **item,
                "source_tla_loc_rank": loc_rank[task_id],
                "prompt_complexity_rank": prompt_rank[task_id],
                "rank_sum": loc_rank[task_id] + prompt_rank[task_id],
                "selection_reasons": reasons,
            }
        )
    return {
        "purpose": (
            "Deterministic early calibration shortlist; it is not a semantic "
            "readiness set and not a claim that source size predicts task hardness."
        ),
        "size": HARD_PILOT_SIZE,
        "heuristic": {
            "source_tla_loc": (
                "Physical lines across imported primary root and dependency "
                "TLA+ modules."
            ),
            "prompt_complexity_score": (
                "prompt_word_count + 12*prompt_list_items + 8*prompt_headings"
            ),
            "selection": (
                "Include all source-ready anchors and the top eight tasks under "
                "each metric, "
                "then fill to 24 by ascending sum of ordinal metric ranks; all "
                "ties break by task_id."
            ),
        },
        "tasks": records,
    }


def validate_slate(data: dict[str, Any]) -> None:
    records = data["tasks"]
    task_ids = [record["task_id"] for record in records]
    if len(records) != EXPECTED_SCORED_COUNT:
        raise ValueError(f"expected {EXPECTED_SCORED_COUNT} scored tasks")
    if task_ids != sorted(task_ids) or len(task_ids) != len(set(task_ids)):
        raise ValueError("scored task records must be uniquely sorted by task_id")
    excluded_ids = set(RESERVE_IDS) | set(RETIRED_REPLACED_IDS)
    if set(task_ids).intersection(excluded_ids):
        raise ValueError("a reserve or replaced task appears in the scored slate")
    replacement_ids = set(REPLACEMENTS.values())
    if not replacement_ids.issubset(task_ids):
        raise ValueError("one or more replacement tasks are missing from the slate")
    provisional = sum(record["provisional_license"] for record in records)
    if provisional != EXPECTED_PROVISIONAL_LICENSE_COUNT:
        raise ValueError(
            "provisional-license allocation drifted: "
            f"expected {EXPECTED_PROVISIONAL_LICENSE_COUNT}, found {provisional}"
        )
    domains = Counter(record["domain"] for record in records)
    categories = Counter(record["category"] for record in records)
    if set(domains).difference(TARGET_DOMAINS):
        raise ValueError(f"unknown benchmark domain: {dict(domains)}")
    if set(categories).difference(CATEGORY_QUOTAS):
        raise ValueError(f"unknown benchmark category: {dict(categories)}")
    if sum(domains.values()) != EXPECTED_SCORED_COUNT:
        raise ValueError("domain allocation does not cover the scored slate")
    if sum(categories.values()) != EXPECTED_SCORED_COUNT:
        raise ValueError("category allocation does not cover the scored slate")
    pilot_ids = [record["task_id"] for record in data["hard_pilot"]["tasks"]]
    if len(pilot_ids) != HARD_PILOT_SIZE or len(pilot_ids) != len(set(pilot_ids)):
        raise ValueError("hard-pilot IDs must be unique and fixed-size")
    if not set(SOURCE_READY_ANCHORS).issubset(pilot_ids):
        raise ValueError("hard pilot must retain all source-ready anchors")
    if not set(pilot_ids).issubset(task_ids):
        raise ValueError("hard pilot must be a subset of the scored slate")


def build_slate(root: Path = ROOT) -> dict[str, Any]:
    manifests = committed_manifest_paths(root)
    if len(manifests) != EXPECTED_PACKAGE_COUNT:
        raise ValueError(
            f"expected {EXPECTED_PACKAGE_COUNT} committed task manifests, "
            f"found {len(manifests)}"
        )

    loaded: list[tuple[TaskSpec, Path]] = [
        (load_model(manifest, TaskSpec), manifest) for manifest in manifests
    ]
    all_ids = [task.task_id for task, _ in loaded]
    if len(all_ids) != len(set(all_ids)):
        raise ValueError("committed task IDs are not unique")
    if not MATURE_OUTSIDE_SELECTION.issubset(all_ids):
        raise ValueError("one or more mature non-selection tasks are missing")
    selection_loaded = [
        item for item in loaded if item[0].task_id not in MATURE_OUTSIDE_SELECTION
    ]
    if len(selection_loaded) != EXPECTED_SELECTION_COUNT:
        raise ValueError(
            f"expected {EXPECTED_SELECTION_COUNT} intake selection candidates"
        )
    if any(task.source is None for task, _ in selection_loaded):
        raise ValueError("intake selection candidate lacks source provenance")
    excluded_ids = set(RESERVE_IDS) | set(RETIRED_REPLACED_IDS)
    selection_ids = {task.task_id for task, _ in selection_loaded}
    if excluded_ids.difference(selection_ids):
        raise ValueError("one or more declared reserve or replaced tasks are missing")
    if set(REPLACEMENTS.values()).difference(selection_ids):
        raise ValueError("one or more declared replacement tasks are missing")
    for task, manifest in loaded:
        if manifest.parent.name != task.task_id:
            raise ValueError(
                f"manifest directory {manifest.parent.name!r} does not match "
                f"task_id {task.task_id!r}"
            )

    selected = [
        (task, manifest)
        for task, manifest in selection_loaded
        if task.task_id not in excluded_ids
    ]
    records = [
        {
            "task_id": task.task_id,
            "domain": task.domain.value,
            "category": task.category.value,
            "manifest_path": manifest.relative_to(root).as_posix(),
            "provisional_license": (
                task.source.license.identifier == PROVISIONAL_LICENSE
            ),
        }
        for task, manifest in sorted(selected, key=lambda item: item[0].task_id)
    ]
    metrics = [_metrics(task, manifest) for task, manifest in selected]
    domains = Counter(record["domain"] for record in records)
    categories = Counter(record["category"] for record in records)
    provisional = sum(record["provisional_license"] for record in records)
    data = {
        "schema_version": "1.0",
        "slate_version": "intake-calibration-150-v1",
        "generated_at": GENERATED_AT,
        "purpose": (
            "Exact artifact-backed intake/calibration selection from committed "
            "packages; inclusion does not imply hidden semantic-evaluation readiness."
        ),
        "allocation_policy": {
            "rule": "source_readiness_before_target_percentages",
            "domain_targets": TARGET_DOMAINS,
            "category_targets": CATEGORY_QUOTAS,
            "domain_delta": {
                domain: domains[domain] - target
                for domain, target in TARGET_DOMAINS.items()
            },
            "category_delta": {
                category: categories[category] - target
                for category, target in CATEGORY_QUOTAS.items()
            },
        },
        "reserve_task_ids": list(RESERVE_IDS),
        "retired_replaced_task_ids": list(RETIRED_REPLACED_IDS),
        "replacements": REPLACEMENTS,
        "counts": {
            "committed_packages": len(manifests),
            "selection_candidates": len(selection_loaded),
            "scored_tasks": len(records),
            "reserve_tasks": len(RESERVE_IDS),
            "retired_replaced_tasks": len(RETIRED_REPLACED_IDS),
            "provisional_license_tasks": provisional,
            "by_domain": dict(sorted(domains.items())),
            "by_category": {
                category: categories[category] for category in CATEGORY_QUOTAS
            },
        },
        "tasks": records,
        "hard_pilot": build_hard_pilot(metrics),
    }
    validate_slate(data)
    return data


def render_slate(data: dict[str, Any]) -> str:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)
    rendered = render_slate(build_slate())
    if args.check:
        if (
            not args.output.is_file()
            or args.output.read_text(encoding="utf-8") != rendered
        ):
            print(f"scored slate drift: regenerate {args.output}", file=sys.stderr)
            return 1
        print(f"scored slate is current: {args.output}")
        return 0
    args.output.write_text(rendered, encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
