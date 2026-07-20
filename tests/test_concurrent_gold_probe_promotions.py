from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

from tla_agent_bench.breadth_semantic import (
    ObservableSemanticContract,
    extract_constant_config,
)
from tla_agent_bench.io import load_model


ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = "registry/declared-surface-gold-probe-smallest10.json"
TASKS = {
    "reusable-thread-barrier-core": {
        "module": "Barrier",
        "source": "upstream/specifications/barriers/Barrier.tla",
        "config": "upstream/specifications/barriers/Barrier.cfg",
        "constants": ["N"],
        "variables": ["pc"],
        "generated": 258,
        "distinct": 64,
        "depth": 7,
    },
    "split-waitset-blocking-queue": {
        "module": "BlockingQueueSplit",
        "source": "upstream/BlockingQueueSplit.tla",
        "config": "upstream/BlockingQueueSplit.cfg",
        "constants": ["BufCapacity", "Consumers", "Producers"],
        "variables": ["buffer", "waitSetC", "waitSetP"],
        "generated": 13_913,
        "distinct": 1_600,
        "depth": 16,
    },
    "auxiliary-variable-lock": {
        "module": "Lock",
        "source": "upstream/specifications/locks_auxiliary_vars/Lock.tla",
        "config": "upstream/specifications/locks_auxiliary_vars/Lock.cfg",
        "constants": [],
        "variables": ["lock", "pc"],
        "generated": 33,
        "distinct": 12,
        "depth": 5,
    },
}


def _script_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _committed_report() -> dict:
    result = subprocess.run(
        ["git", "show", f"HEAD:{REPORT_PATH}"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    )
    return json.loads(result.stdout)


@pytest.mark.parametrize("task_id", TASKS)
def test_promoted_contract_is_the_complete_declared_source_surface(
    task_id: str,
) -> None:
    expected = TASKS[task_id]
    package = ROOT / "breadth-tasks" / task_id
    contract = load_model(
        package / "semantic-contract.yaml", ObservableSemanticContract
    )
    audit = _script_module(
        "build_contract_scaffolding_audit",
        ROOT / "scripts/build_contract_scaffolding_audit.py",
    )
    surface = audit.parse_top_level_surface(
        (package / expected["source"]).read_bytes()
    )

    assert surface["supported"] is True
    assert surface["module_name"] == expected["module"]
    assert surface["constants"] == expected["constants"]
    assert surface["variables"] == expected["variables"]
    assert contract.oracle_module == expected["module"]
    assert contract.candidate_module == "Solution"
    assert contract.constants == expected["constants"]
    assert contract.variables == expected["variables"]
    assert contract.init_operator == "Init"
    assert contract.next_operator == "Next"
    assert contract.allow_stuttering is True


@pytest.mark.parametrize("task_id", TASKS)
def test_promoted_scope_is_exactly_the_committed_probe_extraction(
    task_id: str,
) -> None:
    expected = TASKS[task_id]
    package = ROOT / "breadth-tasks" / task_id
    report = {
        record["task_id"]: record for record in _committed_report()["tasks"]
    }[task_id]
    imported = (package / expected["config"]).read_text(encoding="utf-8")
    permanent = (package / "semantic-small.cfg").read_text(encoding="utf-8")

    assert extract_constant_config(imported) == report["scope"]["constants_only"]
    assert permanent.rstrip("\n") == report["scope"]["constants_only"]


@pytest.mark.parametrize("task_id", TASKS)
def test_promoted_gold_is_the_committed_reversible_header_rename_only(
    task_id: str,
) -> None:
    expected = TASKS[task_id]
    package = ROOT / "breadth-tasks" / task_id
    report = {
        record["task_id"]: record for record in _committed_report()["tasks"]
    }[task_id]
    probe = _script_module(
        "run_declared_surface_gold_probe",
        ROOT / "scripts/run_declared_surface_gold_probe.py",
    )
    source = (package / expected["source"]).read_bytes()
    candidate, rename = probe.verified_header_rename(
        source, expected["module"]
    )

    assert rename == report["header_rename"]
    assert candidate != source
    assert rename["reversible_header_only"] is True


@pytest.mark.parametrize("task_id", TASKS)
def test_committed_probe_records_diagnostic_pass_not_official_pass(
    task_id: str,
) -> None:
    expected = TASKS[task_id]
    report = {
        record["task_id"]: record for record in _committed_report()["tasks"]
    }[task_id]

    assert report["classification"] == "pass"
    assert report["semantic_pass"] is True
    assert report["semantic_equivalence_assessed"] is True
    assert report["official_pass"] is None
    for direction in report["directions"].values():
        assert direction["verdict"] == "pass"
        assert direction["states_generated"] == expected["generated"]
        assert direction["distinct_states"] == expected["distinct"]
        assert direction["depth"] == expected["depth"]
        assert direction["duration_seconds"] < 1.0
