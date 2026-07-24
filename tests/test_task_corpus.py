from __future__ import annotations

import subprocess
from pathlib import Path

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
        ["git", "ls-files", "dataset/tasks/*/task.yaml"],
        cwd=ROOT,
        text=True,
    ).splitlines()
    selected = {ROOT / path for path in paths}
    selected.update(
        ROOT / "dataset" / "tasks" / task_id / "task.yaml"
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

    assert provisional == PROVISIONAL_PRIVATE_TASKS
    assert len(manifests) == 207
