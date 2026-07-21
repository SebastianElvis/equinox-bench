from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import yaml

from tla_agent_bench.breadth_semantic import ObservableSemanticContract


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-new-transactions-exact-config-v1.json"
TASK_IDS = {
    "client-centric-two-phase-locking",
    "mvcc-transaction-termination",
}


def _probe_module():
    spec = importlib.util.spec_from_file_location("transaction_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_transaction_identity_report_uses_exact_source_configs() -> None:
    module = _probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)

    assert report["execution"]["audited_exact_config_semantics"] is True
    assert report["summary"] == {
        "by_classification": {"pass": 2},
        "tasks": 2,
    }
    assert {task["task_id"] for task in report["tasks"]} == TASK_IDS
    for task in report["tasks"]:
        assert task["classification"] == "pass"
        assert set(task["directions"]) == {
            "candidate_behavior_in_oracle",
            "oracle_behavior_in_candidate",
        }
        assert all(
            direction["verdict"] == "pass"
            for direction in task["directions"].values()
        )


def test_promoted_transaction_contracts_are_valid() -> None:
    for task_id in TASK_IDS:
        path = ROOT / "breadth-tasks" / task_id / "semantic-contract.yaml"
        contract = ObservableSemanticContract.model_validate(
            yaml.safe_load(path.read_text(encoding="utf-8"))
        )
        assert contract.oracle_init_operator_path == ["Init"]
        assert contract.oracle_next_operator_path == ["Next"]


def test_mvcc_semantic_config_drops_source_property_directive() -> None:
    config = (
        ROOT
        / "breadth-tasks/mvcc-transaction-termination/semantic-small.cfg"
    ).read_text(encoding="utf-8")

    active_property = re.compile(r"(?m)^\s*PROPERT(?:Y|IES)\b")
    assert active_property.search(config) is None
    assert "Terminates" not in config
