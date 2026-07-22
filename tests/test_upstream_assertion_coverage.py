from __future__ import annotations

import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_upstream_assertion_coverage.py"
TASK_ID = "cactus-double-buffer"
REPORT = ROOT / "breadth-tasks" / TASK_ID / "upstream-assertion-coverage.json"


def test_cactus_assertion_coverage_reproduces_from_unchanged_source() -> None:
    subprocess.run(
        ["uv", "run", "python", str(SCRIPT), "--task-id", TASK_ID, "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_cactus_all_upstream_assertions_are_reached() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["generation"]["source_or_config_modified"] is False
    assert report["execution"]["complete_exhaustive_search"] is True
    assert report["execution"]["distinct_states"] == 4904
    assert report["execution"]["depth"] == 48
    assert {(item["line"], item["coverage_count"]) for item in report["assertions"]} == {
        (344, 1256),
        (359, 628),
        (361, 628),
    }
    assert report["claims"] == {
        "official_pass": None,
        "calibration_acceptance": None,
    }
