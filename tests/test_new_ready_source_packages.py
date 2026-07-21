from __future__ import annotations

import json
from pathlib import Path

from tla_agent_bench.breadth import validate_breadth_task


ROOT = Path(__file__).resolve().parents[1]
TASK_IDS = {
    "saswap-succinct-atomic-swap",
    "minimalstdlib-lockfree-skiplist-reclamation",
}


def test_new_ready_source_packages_are_hash_closed_and_documented() -> None:
    for task_id in TASK_IDS:
        package = ROOT / "breadth-tasks" / task_id
        task, validation = validate_breadth_task(package / "breadth-task.yaml")

        assert validation["valid"] is True
        assert validation["files_verified"] == 8
        assert validation["prompt_verified"] is True
        assert task.source.configs
        rationale = (package / "RATIONALE.md").read_text(encoding="utf-8")
        assert "## What it is" in rationale
        assert "## Why it is chosen" in rationale
        assert "https://github.com/" in rationale


def test_new_source_smoke_results_remain_diagnostic() -> None:
    saswap = json.loads(
        (
            ROOT / "breadth-tasks/saswap-succinct-atomic-swap/source-smoke.json"
        ).read_text(encoding="utf-8")
    )
    skiplist = json.loads(
        (
            ROOT
            / "breadth-tasks/minimalstdlib-lockfree-skiplist-reclamation/source-smoke.json"
        ).read_text(encoding="utf-8")
    )

    assert saswap["diagnostic_only"] is True
    assert saswap["artifact_validation"]["valid"] is True
    assert saswap["sany"]["passed"] is True
    assert saswap["diagnostic_passed"] is False
    assert saswap["gates"]["original_tlc"] is False
    assert saswap["tlc"][0]["passed"] is False
    assert skiplist["diagnostic_only"] is True
    assert skiplist["artifact_validation"]["valid"] is True
    assert skiplist["sany"]["passed"] is True
    assert skiplist["diagnostic_passed"] is True
    assert len(skiplist["tlc"]) == 5
    assert all(config["passed"] for config in skiplist["tlc"])
