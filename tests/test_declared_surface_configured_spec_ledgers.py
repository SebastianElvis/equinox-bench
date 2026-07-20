from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
DFINITY_REPORT = (
    ROOT / "registry/declared-surface-configured-spec-seventh1-v1.json"
)
BOOKKEEPER_REPORT = (
    ROOT / "registry/declared-surface-configured-spec-eighth1-v1.json"
)


def _load_probe_module():
    spec = importlib.util.spec_from_file_location("configured_spec_ledgers", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _read_validated(path: Path) -> dict:
    report = json.loads(path.read_text(encoding="utf-8"))
    _load_probe_module().validate_report(report)
    return report


def test_dfinity_report_freezes_default_memo_infrastructure_error() -> None:
    report = _read_validated(DFINITY_REPORT)
    assert report["probe_version"] == "declared-surface-configured-spec-seventh1-v1"
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"infrastructure_error": 1},
    }
    assert report["official_pass"] is None

    task = report["tasks"][0]
    assert task["task_id"] == "dfinity-ledger-archive"
    assert task["classification"] == "infrastructure_error"
    assert task["semantic_equivalence_assessed"] is False
    assert task["semantic_pass"] is None
    assert task["official_pass"] is None
    assert set(task["directions"]) == {
        "candidate_behavior_in_oracle",
        "oracle_behavior_in_candidate",
    }
    for direction in task["directions"].values():
        assert direction["verdict"] == "infrastructure_error"
        diagnostic = direction["diagnostic"]
        assert diagnostic["sany_exit_code"] == 0
        assert diagnostic["sany_stderr_tail"] == ""
        assert diagnostic["tlc_exit_code"] == 151
        assert (
            "The constant parameter DEFAULT_MEMO is not assigned a value "
            "by the configuration file."
            in diagnostic["tlc_stdout_tail"]
        )


def test_bookkeeper_report_freezes_bidirectional_60_second_timeout() -> None:
    report = _read_validated(BOOKKEEPER_REPORT)
    assert report["probe_version"] == "declared-surface-configured-spec-eighth1-v1"
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"timeout": 1},
    }
    assert report["official_pass"] is None

    task = report["tasks"][0]
    assert task["task_id"] == "bookkeeper-ledger-recovery"
    assert task["classification"] == "timeout"
    assert task["semantic_equivalence_assessed"] is False
    assert task["semantic_pass"] is None
    assert task["official_pass"] is None
    assert set(task["directions"]) == {
        "candidate_behavior_in_oracle",
        "oracle_behavior_in_candidate",
    }
    for direction in task["directions"].values():
        assert direction["verdict"] == "timeout"
        assert 60 <= direction["duration_seconds"] < 61
        assert direction["diagnostic"]["sany_exit_code"] == 0
        assert direction["diagnostic"]["sany_stderr_tail"] == ""
        assert direction["diagnostic"]["tlc_exit_code"] is None


@pytest.mark.parametrize("report_path", [DFINITY_REPORT, BOOKKEEPER_REPORT])
def test_configured_spec_ledger_reports_are_check_reproducible(
    report_path: Path,
) -> None:
    subprocess.run(
        [
            str(ROOT / ".venv/bin/python"),
            str(SCRIPT),
            "--output",
            str(report_path),
            "--check",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
