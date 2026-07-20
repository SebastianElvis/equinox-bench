from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORTS = [
    ROOT / "registry/declared-surface-gold-probe-smallest10.json",
    ROOT / "registry/declared-surface-gold-probe-smallest10-v2.json",
    ROOT / "registry/declared-surface-gold-probe-smallest10-v3.json",
]
V4 = ROOT / "registry/declared-surface-gold-probe-smallest10-v4.json"
EXPECTED_V4 = [
    "multiple-consumer-single-producer-queue",
    "hazmat-secret-store-recovery",
    "ccf-consistency-generic",
    "lock-based-linked-list-queue",
    "pingcap-percolator",
    "kame-orphan-chain-adoption",
    "kame-atomic-shared-orphan-chain",
    "cosmos-anomalies",
    "cartesi-preemptive-batch-recovery",
    "unreliable-failure-detector",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_surface_probe_v4", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_v4_frozen_batch_and_current_selector_advance_after_promotion() -> None:
    module = probe_module()
    metadata, excluded_ids = module._exclude_report_metadata(REPORTS)
    v4_ids = set(module.report_task_ids(V4))
    assert [
        probe["task_id"] for probe in module.frozen_probe_inputs(V4)
    ] == EXPECTED_V4

    excluded_ids.update(v4_ids)
    probes, _ = module.select_probes(exclude_task_ids=excluded_ids)

    assert [item["path"] for item in metadata] == [
        "registry/declared-surface-gold-probe-smallest10.json",
        "registry/declared-surface-gold-probe-smallest10-v2.json",
        "registry/declared-surface-gold-probe-smallest10-v3.json",
    ]
    assert len(excluded_ids) == 40
    assert set(EXPECTED_V4).isdisjoint(probe["task_id"] for probe in probes)
    assert excluded_ids.isdisjoint(probe["task_id"] for probe in probes)
    assert [(probe["source_bytes"], probe["task_id"]) for probe in probes] == (
        sorted((probe["source_bytes"], probe["task_id"]) for probe in probes)
    )
    assert all(
        not (
            ROOT / probe["package_path"] / "semantic-contract.yaml"
        ).exists()
        for probe in probes
    )


def test_v4_snapshot_preserves_ordered_exclusion_evidence_and_policy() -> None:
    module = probe_module()
    v4 = json.loads(V4.read_text(encoding="utf-8"))
    selection = v4["selection"]

    module.validate_report(v4)
    assert v4["probe_version"] == "declared-surface-smallest10-v4"
    assert [task["task_id"] for task in v4["tasks"]] == EXPECTED_V4
    assert selection["exclude_report"] is None
    assert selection["exclude_report_sha256"] is None
    assert selection["exclude_reports"] == [
        {
            "path": report.relative_to(ROOT).as_posix(),
            "sha256": module.sha256(report.read_bytes()),
        }
        for report in REPORTS
    ]
    assert selection["excluded_task_ids"] == sorted(
        {
            task_id
            for report in REPORTS
            for task_id in module.report_task_ids(report)
        }
    )
    assert v4["execution"] == {
        "docker_image": "tla-agent-bench:semantic-current",
        "network": "none",
        "sequential": True,
        "timeout_seconds_per_direction": 60,
    }
    assert v4["diagnostic_only"] is True
    assert v4["official_pass"] is None
    assert all(task["official_pass"] is None for task in v4["tasks"])


def test_v4_exact_header_candidates_and_imported_scopes_are_reproducible() -> None:
    module = probe_module()
    v4 = json.loads(V4.read_text(encoding="utf-8"))

    for task in v4["tasks"]:
        source = (ROOT / task["source_path"]).read_bytes()
        candidate, evidence = module.verified_header_rename(
            source, task["module_name"]
        )
        config = (
            ROOT / task["package_path"] / task["config_local_path"]
        ).read_text(encoding="utf-8")

        assert evidence["source_sha256"] == task["source_sha256"]
        assert evidence["reversible_header_only"] is True
        assert candidate != source
        assert module.constants_only(config) == task["scope"]["constants_only"]


def test_v4_exact_classification_snapshot_has_no_semantic_mismatch() -> None:
    v4 = json.loads(V4.read_text(encoding="utf-8"))
    tasks = {task["task_id"]: task for task in v4["tasks"]}

    assert v4["summary"] == {
        "tasks": 10,
        "by_classification": {
            "infrastructure_error": 5,
            "pass": 2,
            "timeout": 3,
        },
    }
    assert "semantic_mismatch" not in {
        task["classification"] for task in tasks.values()
    }
    assert {
        task_id
        for task_id, task in tasks.items()
        if task["classification"] == "pass"
    } == {
        "kame-orphan-chain-adoption",
        "kame-atomic-shared-orphan-chain",
    }
    assert {
        task_id
        for task_id, task in tasks.items()
        if task["classification"] == "timeout"
    } == {
        "ccf-consistency-generic",
        "cartesi-preemptive-batch-recovery",
        "unreliable-failure-detector",
    }
    for task in tasks.values():
        if task["classification"] == "timeout":
            assert all(
                direction["verdict"] == "timeout"
                and direction["duration_seconds"] >= 60
                for direction in task["directions"].values()
            )

    expected_infrastructure = {
        "multiple-consumer-single-producer-queue": "cons1, cons2, cons3",
        "hazmat-secret-store-recovery": "claude, codex, v1, v2",
        "lock-based-linked-list-queue": "NoVal",
        "pingcap-percolator": "c1, c2, c3",
        "cosmos-anomalies": "Checkpoints, Epochs, LogIndices",
    }
    for task_id, names in expected_infrastructure.items():
        task = tasks[task_id]
        assert task["classification"] == "infrastructure_error"
        assert task["directions"] == {}
        assert (
            f"undeclared root-level finite operator override: {names}"
            in task["error"]
        )


def test_all_v1_through_v4_frozen_reports_validate() -> None:
    module = probe_module()
    for report in [*REPORTS, V4]:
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
