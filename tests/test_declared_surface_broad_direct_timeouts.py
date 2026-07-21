from __future__ import annotations

import importlib.util
import json
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORTS = {
    "poison-apple-blocking-queue": ROOT
    / "registry/declared-surface-broad-eighteenth1-v1.json",
    "pingcap-raft-merge": ROOT
    / "registry/declared-surface-broad-nineteenth1-v1.json",
    "raft-and-fsync": ROOT
    / "registry/declared-surface-broad-twentieth1-v1.json",
}


def probe_module():
    spec = importlib.util.spec_from_file_location("broad_direct_timeouts", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_reports_freeze_source_grounded_bidirectional_timeouts() -> None:
    module = probe_module()
    for expected_task_id, path in REPORTS.items():
        report = json.loads(path.read_text(encoding="utf-8"))
        module.validate_report(report)
        assert report["summary"] == {
            "tasks": 1,
            "by_classification": {"timeout": 1},
        }
        assert report["diagnostic_only"] is True
        assert report["official_pass"] is None
        assert report["execution"]["all_parser_supported_surfaces"] is True
        assert report["execution"]["timeout_seconds_per_direction"] == 60
        assert report["selection"]["surface_selection_policy"] == (
            "explicit_all_parser_supported_no_contract_surfaces_v1"
        )

        task = report["tasks"][0]
        assert task["task_id"] == expected_task_id
        assert task["classification"] == "timeout"
        assert task["semantic_equivalence_assessed"] is False
        assert task["semantic_pass"] is None
        assert task["official_pass"] is None
        assert task["header_rename"]["reversible_header_only"] is True
        assert task["header_rename"]["source_sha256"] == task["source_sha256"]

        export = task["init_next_operator_evidence"]
        assert export["passed"] is True
        assert export["mode"] == "source_grounded_sany_operator_export_v1"
        assert export["root"]["source_sha256"] == task["source_sha256"]
        assert export["state_variables"]["names"] == task["variables"]
        assert task["config_binding_evidence"]["source_sha256"] == task["source_sha256"]
        assert task["config_binding_evidence"]["config_sha256"] == task["config_sha256"]

        assert set(task["directions"]) == {
            "candidate_behavior_in_oracle",
            "oracle_behavior_in_candidate",
        }
        for direction in task["directions"].values():
            assert direction["verdict"] == "timeout"
            assert direction["duration_seconds"] >= 60
            assert direction["diagnostic"]["sany_exit_code"] == 0
            stdout = direction["diagnostic"]["tlc_stdout_tail"]
            progress = re.search(
                r"Progress\(\d+\).*?([\d,]+) states generated.*?"
                r"([\d,]+) distinct states found",
                stdout,
            )
            assert progress is not None
            assert int(progress.group(1).replace(",", "")) > 1_000
            assert int(progress.group(2).replace(",", "")) > 1_000


def test_reports_pass_frozen_check() -> None:
    for report in REPORTS.values():
        subprocess.run(
            [
                str(ROOT / ".venv/bin/python"),
                str(SCRIPT),
                "--output",
                str(report),
                "--check",
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
