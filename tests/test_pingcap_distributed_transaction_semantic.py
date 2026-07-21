from __future__ import annotations

import json
from pathlib import Path

import yaml

from tla_agent_bench.breadth import validate_breadth_task
from tla_agent_bench.breadth_semantic import ObservableSemanticContract


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "breadth-tasks/pingcap-distributed-transaction"
REPORT = ROOT / "registry/declared-surface-upstream-small-pingcap-transaction-v2.json"


def test_pingcap_transaction_package_has_exact_upstream_semantic_gold() -> None:
    _, validation = validate_breadth_task(PACKAGE / "breadth-task.yaml")
    assert validation["valid"] is True
    contract = ObservableSemanticContract.model_validate(
        yaml.safe_load((PACKAGE / "semantic-contract.yaml").read_text(encoding="utf-8"))
    )
    assert contract.oracle_module == "DistributedTransaction"
    assert contract.config_scope_substitutions == {
        "CLIENT_PRIMARY": "ClientPrimary",
        "CLIENT_READ_KEY": "ClientReadKeys",
        "CLIENT_WRITE_KEY": "ClientWriteKeys",
        "KEY": "Keys",
        "OPTIMISTIC_CLIENT": "OptimistiicClient",
        "PESSIMISTIC_CLIENT": "PessimisticClient",
    }
    constants = (PACKAGE / "semantic-small.cfg").read_text(encoding="utf-8")
    assert "c3" not in constants
    assert "k1 = k1" in constants and "k2 = k2" in constants

    task = json.loads(REPORT.read_text(encoding="utf-8"))["tasks"][0]
    assert task["classification"] == "pass"
    assert all(
        (direction["states_generated"], direction["distinct_states"], direction["depth"])
        == (17691, 1722, 22)
        for direction in task["directions"].values()
    )
