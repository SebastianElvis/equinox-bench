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
    assert compact["mechanical_binding"] == "exact"
    assert compact["exact_source_identity"] == "exact_config_pass"
    assert compact["calibration"] == "not_started"
    assert compact["official_eligible"] is False


def test_replacement_filter_returns_exact_open_slots() -> None:
    module = _module()
    records = module.select_records(_registry(), needs_replacement=True)

    assert len(records) == 13
    assert all(
        record["lifecycle"]["replacement"]["state"] == "search_required"
        for record in records
    )


def test_unknown_task_fails_closed() -> None:
    module = _module()
    with pytest.raises(ValueError, match="unknown scored task"):
        module.select_records(_registry(), task_id="not-a-scored-task")
