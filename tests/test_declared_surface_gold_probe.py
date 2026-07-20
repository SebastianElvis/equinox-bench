from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = (
    ROOT
    / "registry/declared-surface-gold-probe-smallest10.json"
)
EXPECTED = [
    "reusable-thread-barrier-core",
    "ewd426-self-stabilizing-token-ring",
    "synchronous-termination-abstraction",
    "kayadb-wal-crash-recovery",
    "split-waitset-blocking-queue",
    "btree-key-value-store-core",
    "auxiliary-variable-lock",
    "asyncio-lock-cancel-holder-bug",
    "spanning-tree-all-topologies",
    "chameneos-concurrency-game",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_surface_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_selection_is_the_first_ten_eligible_smallest_sources() -> None:
    module = probe_module()
    probes, excluded = module.select_probes()

    assert [probe["task_id"] for probe in probes] == EXPECTED
    assert [(probe["source_bytes"], probe["task_id"]) for probe in probes] == (
        sorted((probe["source_bytes"], probe["task_id"]) for probe in probes)
    )
    cutoff = probes[-1]["source_bytes"]
    assert all(
        exclusion["reason"]
        in {
            "init_next_not_verified",
            "header_rename_not_verified",
            "no_imported_config",
            "source_hash_mismatch",
            "working_tree_semantic_contract_present",
        }
        for exclusion in excluded
        if exclusion["source_bytes"] <= cutoff
    )


def test_candidate_generation_is_a_reversible_header_only_rename() -> None:
    module = probe_module()
    probes, _ = module.select_probes()

    for probe in probes:
        source = (ROOT / probe["source_path"]).read_bytes()
        candidate, evidence = module.verified_header_rename(
            source, probe["module_name"]
        )
        assert evidence["reversible_header_only"] is True
        assert evidence["source_sha256"] == module.sha256(source)
        assert candidate != source
        assert len(candidate) - len(source) == len("Solution") - len(
            probe["module_name"]
        )


def test_finite_configs_retain_only_imported_constant_blocks() -> None:
    module = probe_module()
    probes, _ = module.select_probes()
    directive = re.compile(
        r"(?m)^(SPECIFICATION|INIT|NEXT|INVARIANTS?|PROPERTIES?|"
        r"CONSTRAINTS?|CHECK_DEADLOCK|SYMMETRY|ALIAS|VIEW)\b"
    )

    for probe in probes:
        config = (
            ROOT / probe["package_path"] / probe["config_local_path"]
        ).read_text(encoding="utf-8")
        constants = module.constants_only(config)
        assert directive.search(constants) is None


def test_probe_report_is_diagnostic_and_matches_current_selection() -> None:
    module = probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)

    assert report["diagnostic_only"] is True
    assert report["official_pass"] is None
    assert report["execution"]["sequential"] is True
    assert report["execution"]["network"] == "none"
    assert report["execution"]["timeout_seconds_per_direction"] == 60
    assert report["summary"] == {
        "tasks": 10,
        "by_classification": {"infrastructure_error": 1, "pass": 9},
    }
    assert [task["task_id"] for task in report["tasks"]] == EXPECTED
    assert all(task["official_pass"] is None for task in report["tasks"])

    chameneos = report["tasks"][-1]
    assert chameneos["classification"] == "infrastructure_error"
    assert all(
        "unbounded CHOOSE"
        in direction["diagnostic"]["tlc_stdout_tail"]
        for direction in chameneos["directions"].values()
    )
