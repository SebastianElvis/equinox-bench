from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/task_state.py"


def _module():
    spec = importlib.util.spec_from_file_location("task_state", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _registry() -> dict:
    return yaml.safe_load(
        (ROOT / "registry/semantic-readiness.yaml").read_text(encoding="utf-8")
    )


def test_selects_one_task_and_exposes_independent_states() -> None:
    module = _module()
    records = module.select_records(_registry(), task_id="tcp-connection-establishment")
    compact = module.compact_record(records[0])

    assert compact["simple_diagnostics"] == "partial"
    assert compact["source_diagnostic_disposition"] == "clean"
    assert compact["mechanical_binding"] == "exact"
    assert compact["exact_source_identity"] == "exact_config_pass"
    assert compact["calibration"] == "not_started"
    assert compact["official_eligible"] is False


def test_replacement_filter_reports_audited_source_replacements() -> None:
    module = _module()
    records = module.select_records(_registry(), needs_replacement=True)

    assert {record["task_id"] for record in records} == {
        "ccf-raft-model-checking",
        "dfinity-ckbtc",
        "dfinity-subnet-splitting-v1",
        "dfinity-subnet-splitting-v2",
        "dijkstra-scholten-termination-checker",
        "disruptor-mpmc-apalache",
        "disruptor-spmc-apalache",
        "etcd-raft-model-checking",
        "ewd426-self-stabilizing-token-ring",
        "ewd840-json-trace-export",
        "kafka-consumer-group-kip-848",
        "kafka-replication-kraft-v3-5",
        "kame-chunk-allocation",
        "kame-thread-epoch-seqlock-reclamation",
        "kraft-pull-raft",
        "kraft-with-reconfiguration",
        "raft-reconfiguration-add-remove",
        "spanning-algorithm-checker",
        "vsr-revisited",
        "vsr-view-change-assume-new-view-change",
        "vsr-view-change-incremental-resend",
    }
    table = module.render_table(records)
    assert "task_id" in table
    assert table.count("\n") == 23


def test_unknown_task_fails_closed() -> None:
    module = _module()
    with pytest.raises(ValueError, match="unknown scored task"):
        module.select_records(_registry(), task_id="not-a-scored-task")
