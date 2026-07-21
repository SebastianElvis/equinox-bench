from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/declared-surface-upstream-small-safra-timeout120-v1.json"
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"


def test_safra_120_second_retry_remains_fail_closed() -> None:
    assert hashlib.sha256(REPORT.read_bytes()).hexdigest() == (
        "a78cf85dbd98b4a91348676bd884dbe0e6cf932425dfb7c75bf553c285939179"
    )
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"timeout": 1},
    }
    assert report["execution"]["audited_timeout_retry"] is True
    assert report["execution"]["timeout_seconds_per_direction"] == 120
    assert report["selection"]["frozen_input"] == (
        "registry/declared-surface-upstream-small-safra-v2.json"
    )
    task = report["tasks"][0]
    assert task["semantic_pass"] is None
    assert task["semantic_equivalence_assessed"] is False
    expected_progress = {
        "oracle_behavior_in_candidate": (
            "28,484,226 states generated",
            "4,790,670 distinct states found",
            "1,783,300 states left on queue",
        ),
        "candidate_behavior_in_oracle": (
            "28,023,819 states generated",
            "4,717,226 distinct states found",
            "1,756,870 states left on queue",
        ),
    }
    for name, direction in task["directions"].items():
        assert direction["verdict"] == "timeout"
        assert direction["duration_seconds"] >= 120
        assert direction["diagnostic"]["sany_exit_code"] == 0
        tail = direction["diagnostic"]["tlc_stdout_tail"]
        assert all(fragment in tail for fragment in expected_progress[name])

    assert not (
        ROOT
        / "breadth-tasks/safra-asynchronous-termination/semantic-contract.yaml"
    ).exists()
    subprocess.run(
        [str(ROOT / ".venv/bin/python"), str(SCRIPT), "--output", str(REPORT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
