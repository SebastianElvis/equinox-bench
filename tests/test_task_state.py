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

    assert compact["simple_diagnostics"] == "pass"
    assert compact["source_diagnostic_disposition"] == "clean"
    assert compact["mechanical_binding"] == "exact"
    assert compact["exact_source_identity"] == "exact_config_pass"
    assert compact["calibration"] == "not_started"
    assert compact["official_eligible"] is False


def test_replacement_filter_returns_open_scored_slate_slot() -> None:
    module = _module()
    records = module.select_records(_registry(), needs_replacement=True)

    assert [record["task_id"] for record in records] == [
        "phantom-read-copy-update-memory-safety"
    ]
    table = module.render_table(records)
    assert "task_id" in table
    assert table.count("\n") == 3


@pytest.mark.parametrize(
    ("task_id", "simple_state", "source_disposition"),
    [
        ("byzantine-paxos-vote-proof", "fail", "clean"),
        ("cactus-double-buffer", "pass", "clean"),
        (
            "ccf-single-node-consistency",
            "fail",
            "expected_counterexample",
        ),
        ("tlaplus-nano-blockchain-small", "pass", "clean"),
        ("turso-sqlite-wal-transactions", "pass", "clean"),
    ],
)
def test_final_replacements_have_exact_unaccepted_bindings(
    task_id: str,
    simple_state: str,
    source_disposition: str,
) -> None:
    module = _module()
    record = module.select_records(_registry(), task_id=task_id)[0]
    compact = module.compact_record(record)

    assert compact == {
        "task_id": task_id,
        "domain": record["domain"],
        "category": record["category"],
        "source_readiness": record["lifecycle"]["source_readiness"]["state"],
        "simple_diagnostics": simple_state,
        "source_diagnostic_disposition": source_disposition,
        "frontier_diagnostics": "not_recorded",
        "mechanical_binding": "exact",
        "exact_source_identity": "exact_config_pass",
        "calibration": "not_started",
        "replacement": "not_needed",
        "official_eligible": False,
        "official_blockers": record["lifecycle"]["official_score"]["blockers"],
    }
    assert "calibration_not_accepted" in compact["official_blockers"]


def test_unknown_task_fails_closed() -> None:
    module = _module()
    with pytest.raises(ValueError, match="unknown scored task"):
        module.select_records(_registry(), task_id="not-a-scored-task")
