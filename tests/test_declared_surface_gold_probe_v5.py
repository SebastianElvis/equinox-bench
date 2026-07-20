from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORTS = [
    ROOT / "registry/declared-surface-gold-probe-smallest10.json",
    *[
        ROOT / f"registry/declared-surface-gold-probe-smallest10-v{i}.json"
        for i in range(2, 5)
    ],
]
V5 = ROOT / "registry/declared-surface-gold-probe-smallest10-v5.json"
EXPECTED = [
    "cartesi-optimistic-batch-recovery",
    "pingcap-collapse-rollbacks",
    "azure-engine-reclamation-recovery",
    "kame-thread-epoch-seqlock-reclamation",
    "kame-chunk-recycle-microscopic",
    "dfinity-people-parties",
    "flexible-raft",
    "pull-raft",
    "azure-fabric-completion-recovery",
    "ubisoft-task-scheduler",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_surface_probe_v5", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_v5_frozen_inputs_and_cumulative_exclusions_are_exact() -> None:
    module = probe_module()
    report = json.loads(V5.read_text(encoding="utf-8"))
    metadata, previous_ids = module._exclude_report_metadata(REPORTS)

    assert [item["task_id"] for item in report["tasks"]] == EXPECTED
    assert [
        item["task_id"] for item in module.frozen_probe_inputs(V5)
    ] == EXPECTED
    assert len(previous_ids) == 40
    assert report["selection"]["exclude_reports"] == metadata
    assert report["selection"]["excluded_task_ids"] == sorted(previous_ids)
    assert [(item["source_bytes"], item["task_id"]) for item in report["tasks"]] == (
        sorted((item["source_bytes"], item["task_id"]) for item in report["tasks"])
    )


def test_v5_classifications_and_evidence_are_frozen() -> None:
    report = json.loads(V5.read_text(encoding="utf-8"))
    tasks = {item["task_id"]: item for item in report["tasks"]}

    assert report["summary"] == {
        "tasks": 10,
        "by_classification": {
            "infrastructure_error": 4,
            "pass": 4,
            "timeout": 2,
        },
    }
    assert report["official_pass"] is None
    assert all(item["official_pass"] is None for item in tasks.values())
    assert {
        task_id
        for task_id, item in tasks.items()
        if item["classification"] == "pass"
    } == {
        "azure-engine-reclamation-recovery",
        "kame-thread-epoch-seqlock-reclamation",
        "kame-chunk-recycle-microscopic",
        "azure-fabric-completion-recovery",
    }
    assert {
        task_id
        for task_id, item in tasks.items()
        if item["classification"] == "timeout"
    } == {
        "cartesi-optimistic-batch-recovery",
        "dfinity-people-parties",
    }
    for item in tasks.values():
        if item["classification"] == "timeout":
            assert all(
                direction["verdict"] == "timeout"
                and direction["duration_seconds"] >= 60
                for direction in item["directions"].values()
            )

    expected_overrides = {
        "pingcap-collapse-rollbacks": "c1, c2, c3",
        "flexible-raft": "n1, n2, n3, n4, n5, v1, v2",
        "pull-raft": "n1, n2, n3, v1",
        "ubisoft-task-scheduler": "tid1, tid2, uid1, uid2, wid1, wid2",
    }
    for task_id, names in expected_overrides.items():
        assert tasks[task_id]["classification"] == "infrastructure_error"
        assert tasks[task_id]["directions"] == {}
        assert f"undeclared root-level finite operator override: {names}" in (
            tasks[task_id]["error"]
        )


def test_v5_current_selector_advances_past_frozen_batch() -> None:
    module = probe_module()
    _, previous_ids = module._exclude_report_metadata(REPORTS)
    current_exclusions = previous_ids | set(module.report_task_ids(V5))
    probes, _ = module.select_probes(exclude_task_ids=current_exclusions)

    assert set(EXPECTED).isdisjoint(item["task_id"] for item in probes)
    assert [(item["source_bytes"], item["task_id"]) for item in probes] == sorted(
        (item["source_bytes"], item["task_id"]) for item in probes
    )


def test_all_v1_through_v5_reports_validate() -> None:
    module = probe_module()
    for report in [*REPORTS, V5]:
        module.validate_report(json.loads(report.read_text(encoding="utf-8")))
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
