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


def _tracked_manifests() -> list[Path]:
    paths = subprocess.check_output(
        ["git", "ls-files", "breadth-tasks/*/breadth-task.yaml"],
        cwd=ROOT,
        text=True,
    ).splitlines()
    return [ROOT / path for path in paths]


def test_committed_breadth_corpus_is_prompt_ready_and_quota_accounted() -> None:
    manifests = _tracked_manifests()
    categories: Counter[str] = Counter()
    domains: Counter[str] = Counter()

    for manifest in manifests:
        task, result = validate_breadth_task(manifest)
        assert result["prompt_verified"] is True
        assert task.status.value == "prompt_ready"
        categories[task.category.value] += 1
        domains[task.domain.value] += 1

    assert len(manifests) == 146
    assert domains == {"distributed": 90, "concurrent": 56}
    assert categories["scheduling_work_stealing_barriers"] == 11
    assert categories["persistent_recoverable_concurrency"] == 5
    assert categories["weak_memory"] == 0

    additions = sum(
        max(0, quota - categories[category])
        for category, quota in QUOTAS.items()
    )
    reserves = sum(
        max(0, categories[category] - quota)
        for category, quota in QUOTAS.items()
    )
    assert additions == 7
    assert reserves == 3
    assert len(manifests) - reserves + additions == 150
