from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
PROMOTER = ROOT / "scripts/promote_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-broad-twentyfourth1-v1.json"
DFINITY_REPORT = (
    ROOT / "registry/declared-surface-configured-spec-seventh1-v1.json"
)


def probe_module():
    spec = importlib.util.spec_from_file_location("broad_twentyfourth1", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_raft_add_remove_freezes_missing_max_cluster_size() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    probe_module().validate_report(report)

    assert report["probe_version"] == "declared-surface-broad-twentyfourth1-v1"
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"infrastructure_error": 1},
    }
    assert report["diagnostic_only"] is True
    assert report["official_pass"] is None
    assert report["execution"]["audited_config_binding_retry"] is True
    assert report["execution"]["sany_operator_export_preflight"] is True

    task = report["tasks"][0]
    assert task["task_id"] == "raft-reconfiguration-add-remove"
    assert task["classification"] == "infrastructure_error"
    assert task["semantic_equivalence_assessed"] is False
    assert task["semantic_pass"] is None
    assert task["official_pass"] is None
    assert task["inherited_constant_bindings"] == {}
    assert task["header_rename"]["reversible_header_only"] is True

    export = task["init_next_operator_evidence"]
    assert export["passed"] is True
    assert export["operators"]["init"]["name"] == "Init"
    assert export["operators"]["next"]["name"] == "Next"
    assert len(export["state_variables"]["names"]) == 17

    for direction in task["directions"].values():
        assert direction["verdict"] == "infrastructure_error"
        diagnostic = direction["diagnostic"]
        assert diagnostic["sany_exit_code"] == 0
        assert diagnostic["sany_stderr_tail"] == ""
        assert diagnostic["tlc_exit_code"] == 151
        assert (
            "The constant parameter MaxClusterSize is not assigned a value "
            "by the configuration file."
            in diagnostic["tlc_stdout_tail"]
        )


def test_pinned_artifacts_do_not_supply_missing_constant_values() -> None:
    raft_package = ROOT / "breadth-tasks/raft-reconfiguration-add-remove"
    raft_manifest = yaml.safe_load(
        (raft_package / "breadth-task.yaml").read_text(encoding="utf-8")
    )
    raft_config = (
        raft_package
        / "upstream/specifications/standard-raft/RaftWithReconfigAddRemove.cfg"
    ).read_text(encoding="utf-8")
    raft_source = (
        raft_package
        / "upstream/specifications/standard-raft/RaftWithReconfigAddRemove.tla"
    ).read_text(encoding="utf-8")
    assert "MinClusterSize = 2" in raft_config
    assert "MaxClusterSize =" not in raft_config
    assert "MinClusterSize, MaxClusterSize" in raft_source
    assert not any(
        item["role"] == "dependency" and item["local_path"].endswith(".tla")
        for item in raft_manifest["local_files"]
    )

    dfinity_package = ROOT / "breadth-tasks/dfinity-ledger-archive"
    dfinity_manifest = yaml.safe_load(
        (dfinity_package / "breadth-task.yaml").read_text(encoding="utf-8")
    )
    dfinity_config = (
        dfinity_package / "upstream/tla/ledger-archive/Ledger.cfg"
    ).read_text(encoding="utf-8")
    assert dfinity_config.splitlines() == [
        "SPECIFICATION Spec",
        r"\* Add statements after this line.",
    ]
    assert "DEFAULT_MEMO" not in dfinity_config
    assert all(
        not item["local_path"].endswith("Ledger_TLC.tla")
        for item in dfinity_manifest["local_files"]
    )

    dfinity_report = json.loads(DFINITY_REPORT.read_text(encoding="utf-8"))
    dfinity = dfinity_report["tasks"][0]
    assert dfinity["task_id"] == "dfinity-ledger-archive"
    assert dfinity["inherited_constant_bindings"] == {}
    assert dfinity["semantic_pass"] is None


def test_infrastructure_report_plans_no_promotions() -> None:
    completed = subprocess.run(
        [
            str(ROOT / ".venv/bin/python"),
            str(PROMOTER),
            str(REPORT),
            "--dry-run",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    plan = json.loads(completed.stdout)
    assert plan["passing_records"] == 0
    assert plan["promoted_task_ids"] == []
    assert plan["planned_files"] == []


def test_raft_report_passes_frozen_check() -> None:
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
