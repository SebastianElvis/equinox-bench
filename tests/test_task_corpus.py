from __future__ import annotations

import subprocess
from collections import Counter
from pathlib import Path

import yaml

from tla_agent_bench.intake import PROMPT_READY_STATUSES, validate_intake_task


ROOT = Path(__file__).resolve().parents[1]

PROVISIONAL_PRIVATE_TASKS = {
    "alpha-memory-load-store",
    "alpha-memory-barrier",
    "alpha-memory-llsc",
    "alpha-memory-llsc-barrier",
    "alpha-memory-full",
    "wildfire-cache-coherence",
}

def _task_manifests() -> list[Path]:
    paths = subprocess.check_output(
        ["git", "ls-files", "tasks/*/task.yaml"],
        cwd=ROOT,
        text=True,
    ).splitlines()
    selected = {ROOT / path for path in paths}
    selected.update(
        ROOT / "tasks" / task_id / "task.yaml"
        for task_id in PROVISIONAL_PRIVATE_TASKS
    )
    return sorted(selected)


def test_unified_task_corpus_is_prompt_ready_and_quota_accounted() -> None:
    manifests = _task_manifests()
    provisional: set[str] = set()

    for manifest in manifests:
        task, result = validate_intake_task(manifest)
        assert task.curator_status in PROMPT_READY_STATUSES
        assert result["prompt_verified"] is (
            task.curator_status == "prompt_ready"
        )
        if task.source.license.identifier == "license_pending_private_calibration_only":
            provisional.add(task.task_id)

    slate = yaml.safe_load(
        (ROOT / "registry/scored-slate.yaml").read_text(encoding="utf-8")
    )
    scored = slate["tasks"]
    scored_domains = Counter(item["domain"] for item in scored)
    scored_categories = Counter(item["category"] for item in scored)

    assert len(manifests) == slate["counts"]["committed_packages"]
    assert provisional == PROVISIONAL_PRIVATE_TASKS
    assert len(scored) == 150
    assert scored_domains == slate["counts"]["by_domain"]
    assert scored_categories == {
        category: count
        for category, count in slate["counts"]["by_category"].items()
        if count
    }
    assert {item["manifest_path"] for item in scored}.issubset(
        {str(path.relative_to(ROOT)) for path in manifests}
    )
