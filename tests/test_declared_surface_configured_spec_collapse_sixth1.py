from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
COLLAPSE_REPORT = (
    ROOT / "registry/declared-surface-configured-spec-collapse-alias-v1.json"
)
SIXTH_REPORT = ROOT / "registry/declared-surface-configured-spec-sixth1-v1.json"


def _load_probe_module():
    spec = importlib.util.spec_from_file_location("configured_spec_collapse", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _read_validated(path: Path) -> dict:
    report = json.loads(path.read_text(encoding="utf-8"))
    _load_probe_module().validate_report(report)
    return report


def test_collapse_report_freezes_exact_finite_operator_infrastructure_error() -> None:
    report = _read_validated(COLLAPSE_REPORT)
    assert report["probe_version"] == (
        "declared-surface-configured-spec-collapse-alias-v1"
    )
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"infrastructure_error": 1},
    }
    assert report["official_pass"] is None

    task = report["tasks"][0]
    assert task["task_id"] == "pingcap-collapse-rollbacks"
    assert task["classification"] == "infrastructure_error"
    assert task["directions"] == {}
    assert task["semantic_equivalence_assessed"] is None
    assert task["semantic_pass"] is None
    assert task["official_pass"] is None
    assert json.loads(task["error"]) == {
        "valid": False,
        "error": "undeclared root-level finite operator override: c1, c2, c3",
    }

    assert task["config_local_path"] == "upstream/CollapseRollbacks/Test1.cfg"
    assert task["config_sha256"] == (
        "aa10cc2ad60261f2aaa3bf1367c3bca877d3d5b30137bcd2ddf11035089a5805"
    )
    assert task["scope"]["constants_only"] == (
        "CONSTANT\n"
        "  c1 = c1\n"
        "  c2 = c2\n"
        "  c3 = c3\n"
        "  KEY <- Key\n"
        "  CLIENT <- Client\n"
        "  CLIENT_PRIMARY_KEY <- ClientPrimaryKey"
    )

    evidence = task["configured_spec_alias_evidence"]
    assert evidence["root"] == {
        "module": "CollapseRollbacks",
        "source_path": (
            "breadth-tasks/pingcap-collapse-rollbacks/upstream/CollapseRollbacks/"
            "CollapseRollbacks.tla"
        ),
        "source_sha256": (
            "22e517abe23f054b5755ec05336f33fbe88e0c09241282535da7666600e0b3b6"
        ),
    }
    assert evidence["config"]["specification"] == {
        "directive_line": 14,
        "line": 14,
        "name": "PercolatorSpec",
        "name_line": 15,
        "name_text": "PercolatorSpec",
        "text": "SPECIFICATION",
    }
    assert evidence["operators"]["init"]["source_line"] == 339
    assert evidence["operators"]["init"]["source_text"] == "Init =="
    assert evidence["operators"]["next"]["source_line"] == 337
    assert evidence["operators"]["next"]["source_text"] == (
        "Next == \\E c \\in CLIENT : ClientOp(c)"
    )


def test_sixth_report_freezes_ubisoft_bidirectional_60_second_timeout() -> None:
    report = _read_validated(SIXTH_REPORT)
    assert report["probe_version"] == "declared-surface-configured-spec-sixth1-v1"
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"timeout": 1},
    }
    assert report["official_pass"] is None

    task = report["tasks"][0]
    assert task["task_id"] == "ubisoft-task-scheduler"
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
        assert direction["diagnostic"]["tlc_exit_code"] is None


@pytest.mark.parametrize("report_path", [COLLAPSE_REPORT, SIXTH_REPORT])
def test_configured_spec_reports_are_check_reproducible(report_path: Path) -> None:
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
