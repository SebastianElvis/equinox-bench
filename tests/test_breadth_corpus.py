from __future__ import annotations

import subprocess
from collections import Counter
from pathlib import Path

from tla_agent_bench.breadth import validate_breadth_task


ROOT = Path(__file__).resolve().parents[1]

QUOTAS = {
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

PROVISIONAL_PRIVATE_TASKS = {
    "alpha-memory-load-store",
    "alpha-memory-barrier",
    "alpha-memory-llsc",
    "alpha-memory-llsc-barrier",
    "alpha-memory-full",
    "wildfire-cache-coherence",
}

RESERVE_TASKS = {
    "resource-allocator-refinement",
    "scheduling-resource-allocator",
    "simple-resource-allocator",
}

RETIRED_REPLACED_TASKS = {
    "abstract-thread-barrier",
    "nonblocking-atomic-commit-state-model",
    "zookeeper-system-3-7",
    "zookeeper-zab",
    "cometbft-light-client-accountability",
    "cometbft-light-client-attacks",
    "cometbft-light-client-detection",
    "ccf-consistency-generic",
    "btree-key-value-store-core",
    "distributed-spanning-tree",
}


def _selected_manifests() -> list[Path]:
    paths = subprocess.check_output(
        ["git", "ls-files", "breadth-tasks/*/breadth-task.yaml"],
        cwd=ROOT,
        text=True,
    ).splitlines()
    selected = {ROOT / path for path in paths}
    selected.update(
        ROOT / "breadth-tasks" / task_id / "breadth-task.yaml"
        for task_id in PROVISIONAL_PRIVATE_TASKS
    )
    return sorted(selected)


def test_selected_breadth_corpus_is_prompt_ready_and_quota_accounted() -> None:
    manifests = _selected_manifests()
    categories: Counter[str] = Counter()
    domains: Counter[str] = Counter()
    provisional: set[str] = set()
    scored_categories: Counter[str] = Counter()
    scored_domains: Counter[str] = Counter()

    for manifest in manifests:
        task, result = validate_breadth_task(manifest)
        assert result["prompt_verified"] is True
        assert task.status.value == "prompt_ready"
        categories[task.category.value] += 1
        domains[task.domain.value] += 1
        if task.task_id not in RESERVE_TASKS | RETIRED_REPLACED_TASKS:
            scored_categories[task.category.value] += 1
            scored_domains[task.domain.value] += 1
        if task.source.license.identifier == "license_pending_private_calibration_only":
            provisional.add(task.task_id)

    assert len(manifests) == 163
    assert domains == {"distributed": 98, "concurrent": 65}
    assert categories["scheduling_work_stealing_barriers"] == 12
    assert categories["persistent_recoverable_concurrency"] == 6
    assert categories["weak_memory"] == 6
    assert provisional == PROVISIONAL_PRIVATE_TASKS
    assert scored_domains == {"distributed": 90, "concurrent": 60}
    assert scored_categories == QUOTAS
    assert len(manifests) - len(RESERVE_TASKS | RETIRED_REPLACED_TASKS) == 150
