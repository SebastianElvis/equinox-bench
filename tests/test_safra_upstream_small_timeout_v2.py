from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/declared-surface-upstream-small-safra-v2.json"
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"


def test_safra_upstream_small_timeout_is_sany_clean_and_fail_closed() -> None:
    assert hashlib.sha256(REPORT.read_bytes()).hexdigest() == (
        "ee1f0c8cf4d6b3caf7d6b6ed86a22468b794406c3e42a48a586e8edc8485ebac"
    )
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"timeout": 1},
    }
    task = report["tasks"][0]
    assert task["task_id"] == "safra-asynchronous-termination"
    assert task["config_sha256"] == (
        "f0869ebeddcdec5b0208014218a946532c01fdb34130579acff081ed6e883f2a"
    )
    assert task["semantic_equivalence_assessed"] is False
    assert task["semantic_pass"] is None
    for direction in task["directions"].values():
        assert direction["verdict"] == "timeout"
        assert direction["duration_seconds"] >= 60
        assert direction["diagnostic"]["sany_exit_code"] == 0
        assert "Finished computing initial states: 192 distinct states" in (
            direction["diagnostic"]["tlc_stdout_tail"]
        )
        assert "states left on queue" in direction["diagnostic"]["tlc_stdout_tail"]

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
