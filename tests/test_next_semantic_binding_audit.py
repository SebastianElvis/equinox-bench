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
    assert report["summary"]["tasks_without_contract"] == 83
    tasks = report["tasks"]
    assert len(tasks) == len({task["task_id"] for task in tasks}) == 83
    assert sum(report["summary"]["by_group"].values()) == 83


def test_promoted_dfinity_tasks_leave_the_binding_queue() -> None:
    report = yaml.safe_load(REPORT.read_text(encoding="utf-8"))
    tasks = {task["task_id"]: task for task in report["tasks"]}
    first = report["recommended_batches"][0]
    assert first["name"] == "prompt_alignment_then_exact_direct_probe"
    assert first["count"] == 0
    assert first["task_ids"] == []
    for task_id in ["dfinity-file-based-lease", "dfinity-sns-swap"]:
        assert task_id not in tasks
        assert (ROOT / "breadth-tasks" / task_id / "semantic-contract.yaml").is_file()
