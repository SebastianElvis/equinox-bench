from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from tla_agent_bench.breadth_semantic import (
    ObservableSemanticContract,
    extract_constant_config,
)


ROOT = Path(__file__).resolve().parents[1]
REPORT = (
    ROOT / "registry/declared-surface-direct-next3-exact-config-v1.json"
)
TASKS = {
    "simple-resource-allocator": {
        "config": "upstream/specifications/allocator/SimpleAllocator.cfg",
        "generated": 2_033,
        "distinct": 400,
        "depth": 6,
    },
    "one-shot-chain-replication": {
        "config": "upstream/spec.cfg",
        "generated": 162_899,
        "distinct": 36_774,
        "depth": 20,
    },
    "scheduling-resource-allocator": {
        "config": "upstream/specifications/allocator/SchedulingAllocator.cfg",
        "generated": 7_544,
        "distinct": 1_690,
        "depth": 7,
    },
}


def _report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_direct_next3_report_is_strict_exact_config_identity() -> None:
    report = _report()

    assert report["execution"]["audited_exact_config_semantics"] is True
    assert report["execution"]["network"] == "none"
    assert report["summary"] == {
        "by_classification": {"pass": 3},
        "tasks": 3,
    }
    assert {task["task_id"] for task in report["tasks"]} == set(TASKS)


@pytest.mark.parametrize("task_id", TASKS)
def test_direct_next3_promotions_preserve_scope_and_behavior(
    task_id: str,
) -> None:
    expected = TASKS[task_id]
    package = ROOT / "breadth-tasks" / task_id
    task = {item["task_id"]: item for item in _report()["tasks"]}[task_id]
    contract = ObservableSemanticContract.model_validate(
        yaml.safe_load(
            (package / "semantic-contract.yaml").read_text(encoding="utf-8")
        )
    )
    source_config = (package / expected["config"]).read_text(encoding="utf-8")
    semantic_config = (package / "semantic-small.cfg").read_text(
        encoding="utf-8"
    )

    assert semantic_config.rstrip("\n") == extract_constant_config(source_config)
    assert task["classification"] == "pass"
    assert task["semantic_equivalence_assessed"] is True
    assert task["semantic_pass"] is True
    assert task["official_pass"] is None
    assert task["header_rename"]["reversible_header_only"] is True
    assert contract.oracle_init_operator_path == task["oracle_init_operator_path"]
    assert contract.oracle_next_operator_path == task["oracle_next_operator_path"]
    for direction in task["directions"].values():
        assert direction["verdict"] == "pass"
        assert direction["states_generated"] == expected["generated"]
        assert direction["distinct_states"] == expected["distinct"]
        assert direction["depth"] == expected["depth"]
