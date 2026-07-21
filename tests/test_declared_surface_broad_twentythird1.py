from __future__ import annotations

import importlib.util
import json
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-broad-twentythird1-v1.json"


def probe_module():
    spec = importlib.util.spec_from_file_location("broad_twentythird1", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_kraft_pull_raft_freezes_source_grounded_tlc_timeouts() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    probe_module().validate_report(report)

    assert report["probe_version"] == "declared-surface-broad-twentythird1-v1"
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"timeout": 1},
    }
    assert report["diagnostic_only"] is True
    assert report["official_pass"] is None
    assert report["execution"]["all_parser_supported_surfaces"] is True
    assert report["execution"]["sany_operator_export_preflight"] is True
    assert report["execution"]["audited_config_binding_retry"] is True
    assert report["execution"]["timeout_seconds_per_direction"] == 60
    assert report["selection"]["surface_selection_policy"] == (
        "explicit_all_parser_supported_no_contract_surfaces_v1"
    )

    task = report["tasks"][0]
    assert task["task_id"] == "kraft-pull-raft"
    assert task["classification"] == "timeout"
    assert task["semantic_equivalence_assessed"] is False
    assert task["semantic_pass"] is None
    assert task["official_pass"] is None
    assert task["header_rename"]["reversible_header_only"] is True
    assert task["header_rename"]["source_sha256"] == task["source_sha256"]

    export = task["init_next_operator_evidence"]
    assert export["passed"] is True
    assert export["mode"] == "source_grounded_sany_operator_export_v1"
    assert export["result"]["exit_code"] == 0
    assert export["root"]["module"] == "KRaft"
    assert export["root"]["source_sha256"] == task["source_sha256"]
    assert export["operators"]["init"]["name"] == "Init"
    assert export["operators"]["next"]["name"] == "Next"
    assert export["state_variables"]["names"] == task["variables"]
    assert len(task["variables"]) == 13

    binding = task["config_binding_evidence"]
    assert binding["mode"] == "audited_source_grounded_config_bindings_v1"
    assert binding["source_sha256"] == task["source_sha256"]
    assert binding["config_sha256"] == task["config_sha256"]
    assert binding["config_local_path"] == (
        "upstream/specifications/pull-raft/KRaft.cfg"
    )

    assert set(task["directions"]) == {
        "candidate_behavior_in_oracle",
        "oracle_behavior_in_candidate",
    }
    for direction in task["directions"].values():
        assert direction["verdict"] == "timeout"
        assert direction["duration_seconds"] >= 60
        assert direction["diagnostic"]["sany_exit_code"] == 0
        assert direction["diagnostic"]["sany_stderr_tail"] == ""
        progress = re.search(
            r"Progress\(\d+\).*?([\d,]+) states generated.*?"
            r"([\d,]+) distinct states found",
            direction["diagnostic"]["tlc_stdout_tail"],
        )
        assert progress is not None
        assert int(progress.group(1).replace(",", "")) >= 71_000
        assert int(progress.group(2).replace(",", "")) >= 24_000


def test_kraft_pull_raft_frozen_report_passes_check() -> None:
    subprocess.run(
        [
            str(ROOT / ".venv/bin/python"),
            str(SCRIPT),
            "--output",
            str(REPORT),
            "--check",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
