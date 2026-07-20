from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
V1 = ROOT / "registry/declared-surface-gold-probe-smallest10.json"
V2 = ROOT / "registry/declared-surface-gold-probe-smallest10-v2.json"
V3 = ROOT / "registry/declared-surface-gold-probe-smallest10-v3.json"
EXPECTED_V3 = [
    "ewd840-ring-termination",
    "kame-chunk-claim-publication",
    "disruptor-mpmc",
    "teaching-concurrency-simple-regular",
    "kame-separate-counts-orphan-chain",
    "herlihy-wing-prophecy-queue",
    "spanning-tree-topology",
    "byzantine-paxos-consensus",
    "bounded-btree-operations",
    "yoyo-election-all-graphs",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_surface_probe_v3", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_v3_frozen_batch_and_current_selector_advance_after_promotion() -> None:
    module = probe_module()
    v2_ids = set(module.report_task_ids(V2))
    v3_ids = set(module.report_task_ids(V3))
    assert [
        probe["task_id"] for probe in module.frozen_probe_inputs(V3)
    ] == EXPECTED_V3

    probes, _ = module.select_probes(exclude_task_ids=v2_ids | v3_ids)

    assert set(EXPECTED_V3).isdisjoint(probe["task_id"] for probe in probes)
    assert v2_ids.isdisjoint(probe["task_id"] for probe in probes)
    assert [(probe["source_bytes"], probe["task_id"]) for probe in probes] == (
        sorted((probe["source_bytes"], probe["task_id"]) for probe in probes)
    )
    assert all(
        not (
            ROOT / probe["package_path"] / "semantic-contract.yaml"
        ).exists()
        for probe in probes
    )


def test_v3_snapshot_records_exact_v2_exclusion_and_execution_policy() -> None:
    module = probe_module()
    v2 = json.loads(V2.read_text(encoding="utf-8"))
    v3 = json.loads(V3.read_text(encoding="utf-8"))
    selection = v3["selection"]

    module.validate_report(v3)
    assert v3["probe_version"] == "declared-surface-smallest10-v3"
    assert [task["task_id"] for task in v3["tasks"]] == EXPECTED_V3
    assert selection["exclude_report"] == (
        "registry/declared-surface-gold-probe-smallest10-v2.json"
    )
    assert selection["exclude_report_sha256"] == module.sha256(V2.read_bytes())
    assert selection["excluded_task_ids"] == sorted(
        task["task_id"] for task in v2["tasks"]
    )
    assert v3["execution"] == {
        "docker_image": "tla-agent-bench:semantic-current",
        "network": "none",
        "sequential": True,
        "timeout_seconds_per_direction": 60,
    }
    assert v3["diagnostic_only"] is True
    assert v3["official_pass"] is None
    assert all(task["official_pass"] is None for task in v3["tasks"])


def test_v3_exact_header_candidates_and_imported_scopes_are_reproducible() -> None:
    module = probe_module()
    v3 = json.loads(V3.read_text(encoding="utf-8"))

    for task in v3["tasks"]:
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


def test_v3_classification_snapshot_has_no_semantic_mismatch() -> None:
    v3 = json.loads(V3.read_text(encoding="utf-8"))
    tasks = {task["task_id"]: task for task in v3["tasks"]}

    assert v3["summary"] == {
        "tasks": 10,
        "by_classification": {
            "infrastructure_error": 2,
            "pass": 7,
            "timeout": 1,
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
        "ewd840-ring-termination",
        "kame-chunk-claim-publication",
        "teaching-concurrency-simple-regular",
        "kame-separate-counts-orphan-chain",
        "spanning-tree-topology",
        "byzantine-paxos-consensus",
        "yoyo-election-all-graphs",
    }

    disruptor = tasks["disruptor-mpmc"]
    assert disruptor["classification"] == "timeout"
    assert all(
        direction["verdict"] == "timeout"
        and direction["duration_seconds"] >= 60
        for direction in disruptor["directions"].values()
    )

    prophecy = tasks["herlihy-wing-prophecy-queue"]
    assert prophecy["classification"] == "infrastructure_error"
    assert prophecy["directions"] == {}
    assert "undeclared root-level finite operator override: null" in (
        prophecy["error"]
    )

    btree = tasks["bounded-btree-operations"]
    assert btree["classification"] == "infrastructure_error"
    assert btree["directions"] == {}
    assert "undeclared root-level finite operator override: MISSING, NIL" in (
        btree["error"]
    )


def test_v1_v2_v3_frozen_reports_all_validate() -> None:
    module = probe_module()
    for report in (V1, V2, V3):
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
