from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
V1 = ROOT / "registry/declared-surface-gold-probe-smallest10.json"
V2 = ROOT / "registry/declared-surface-gold-probe-smallest10-v2.json"
EXPECTED_V2 = [
    "asynchronous-termination-abstraction",
    "bounded-blocking-queue",
    "asynchronous-byzantine-agreement",
    "peterson-lock-refinement",
    "poison-pill-blocking-queue",
    "disruptor-spmc",
    "dining-philosophers",
    "resource-allocator-implementation",
    "safra-asynchronous-termination",
    "bosco-one-step-core",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_surface_probe_v2", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_v2_frozen_batch_and_current_selector_advance_after_promotion() -> None:
    module = probe_module()
    v1_ids = set(module.report_task_ids(V1))
    v2_ids = set(module.report_task_ids(V2))
    assert [
        probe["task_id"] for probe in module.frozen_probe_inputs(V2)
    ] == EXPECTED_V2

    probes, _ = module.select_probes(exclude_task_ids=v1_ids | v2_ids)

    assert set(EXPECTED_V2).isdisjoint(probe["task_id"] for probe in probes)
    assert v1_ids.isdisjoint(probe["task_id"] for probe in probes)
    assert [(probe["source_bytes"], probe["task_id"]) for probe in probes] == (
        sorted((probe["source_bytes"], probe["task_id"]) for probe in probes)
    )


def test_frozen_inputs_make_v1_and_v2_validation_stable() -> None:
    module = probe_module()
    v1 = json.loads(V1.read_text(encoding="utf-8"))
    v2 = json.loads(V2.read_text(encoding="utf-8"))

    module.validate_report(v1)
    module.validate_report(v2)
    assert [
        probe["task_id"] for probe in module.frozen_probe_inputs(V1)
    ] == [task["task_id"] for task in v1["tasks"]]
    assert [
        probe["task_id"] for probe in module.frozen_probe_inputs(V2)
    ] == EXPECTED_V2
    subprocess.run(
        [
            str(ROOT / ".venv/bin/python"),
            str(SCRIPT),
            "--output",
            str(V1),
            "--check",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_v2_records_exact_exclusion_scope_and_diagnostic_policy() -> None:
    module = probe_module()
    v1 = json.loads(V1.read_text(encoding="utf-8"))
    v2 = json.loads(V2.read_text(encoding="utf-8"))
    selection = v2["selection"]

    assert v2["probe_version"] == "declared-surface-smallest10-v2"
    assert selection["exclude_report"] == (
        "registry/declared-surface-gold-probe-smallest10.json"
    )
    assert selection["exclude_report_sha256"] == module.sha256(V1.read_bytes())
    assert selection["excluded_task_ids"] == sorted(
        task["task_id"] for task in v1["tasks"]
    )
    assert v2["execution"]["sequential"] is True
    assert v2["execution"]["network"] == "none"
    assert v2["execution"]["timeout_seconds_per_direction"] == 60
    assert v2["diagnostic_only"] is True
    assert v2["official_pass"] is None
    assert all(task["official_pass"] is None for task in v2["tasks"])


def test_v2_exact_sources_candidates_and_imported_scopes_remain_reproducible() -> None:
    module = probe_module()
    v2 = json.loads(V2.read_text(encoding="utf-8"))

    for task in v2["tasks"]:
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


def test_v2_results_distinguish_pass_timeout_and_infrastructure() -> None:
    v2 = json.loads(V2.read_text(encoding="utf-8"))
    tasks = {task["task_id"]: task for task in v2["tasks"]}

    assert v2["summary"] == {
        "tasks": 10,
        "by_classification": {
            "infrastructure_error": 2,
            "pass": 4,
            "timeout": 4,
        },
    }
    assert {
        task_id
        for task_id, task in tasks.items()
        if task["classification"] == "pass"
    } == {
        "bounded-blocking-queue",
        "peterson-lock-refinement",
        "dining-philosophers",
        "resource-allocator-implementation",
    }
    assert {
        task_id
        for task_id, task in tasks.items()
        if task["classification"] == "timeout"
    } == {
        "asynchronous-termination-abstraction",
        "asynchronous-byzantine-agreement",
        "disruptor-spmc",
        "bosco-one-step-core",
    }
    for task in tasks.values():
        if task["classification"] == "timeout":
            assert all(
                direction["verdict"] == "timeout"
                and direction["duration_seconds"] >= 60
                for direction in task["directions"].values()
            )

    poison = tasks["poison-pill-blocking-queue"]
    assert poison["classification"] == "infrastructure_error"
    assert "Poison" not in poison["constants"]
    assert "Poison = Poison" in poison["scope"]["constants_only"]
    assert all(
        direction["diagnostic"]["sany_exit_code"] == 0
        and direction["diagnostic"]["tlc_exit_code"] == 75
        for direction in poison["directions"].values()
    )

    safra = tasks["safra-asynchronous-termination"]
    assert safra["classification"] == "infrastructure_error"
    assert all(
        direction["diagnostic"]["sany_exit_code"] == 255
        and "Cannot find source file for module Functions"
        in direction["diagnostic"]["sany_stdout_tail"]
        and direction["diagnostic"]["tlc_exit_code"] is None
        for direction in safra["directions"].values()
    )
