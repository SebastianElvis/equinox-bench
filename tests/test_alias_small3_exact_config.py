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
REPORT = ROOT / "registry/declared-surface-alias-small3-v1.json"
PASSES = {
    "resource-allocator-refinement": {
        "config": "upstream/specifications/allocator/AllocatorRefinement.cfg",
        "generated": 7_544,
        "distinct": 1_690,
        "depth": 7,
    },
    "nonblocking-atomic-commit": {
        "config": "upstream/specifications/acp/ACP_NB_TLC.cfg",
        "generated": 28_272,
        "distinct": 4_284,
        "depth": 19,
    },
}


def _report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_alias_small3_report_uses_strict_exact_config_semantics() -> None:
    report = _report()

    assert report["execution"]["audited_config_binding_retry"] is True
    assert report["execution"]["audited_configured_spec_alias_retry"] is True
    assert report["execution"]["audited_exact_config_semantics"] is True
    assert report["execution"]["network"] == "none"
    assert report["summary"] == {
        "by_classification": {"pass": 2, "timeout": 1},
        "tasks": 3,
    }


@pytest.mark.parametrize("task_id", PASSES)
def test_alias_small3_passes_preserve_scope_and_behavior(task_id: str) -> None:
    expected = PASSES[task_id]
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


def test_saswap_timeout_stays_neutral_and_unpromoted() -> None:
    task = {
        item["task_id"]: item for item in _report()["tasks"]
    }["saswap-succinct-atomic-swap"]
    package = ROOT / "breadth-tasks/saswap-succinct-atomic-swap"

    assert task["classification"] == "timeout"
    assert task["semantic_equivalence_assessed"] is False
    assert task["semantic_pass"] is None
    assert task["official_pass"] is None
    assert {value["verdict"] for value in task["directions"].values()} == {
        "timeout"
    }
    assert not (package / "semantic-contract.yaml").exists()
    assert not (package / "semantic-small.cfg").exists()
