from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-configured-spec-cosmos-alias-v1.json"


def _load_probe_module():
    spec = importlib.util.spec_from_file_location("configured_spec_infra", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_cosmos_module_scoped_finite_overrides_are_source_grounded() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    task = report["tasks"][0]
    bindings, evidence = _load_probe_module().infer_audited_config_bindings(task)

    assert bindings["module_scoped_operator_overrides"] == {
        "Checkpoints": {"module": "CosmosDB", "expression": "{0,1,2,3,4}"},
        "Epochs": {"module": "CosmosDB", "expression": "{1,2,3,4}"},
        "LogIndices": {"module": "CosmosDB", "expression": "{1,2,3,4}"},
    }
    entries = [
        item
        for item in evidence["assignments"]
        if item["kind"] == "module_scoped_operator_override"
    ]
    assert {item["name"] for item in entries} == {
        "Checkpoints",
        "Epochs",
        "LogIndices",
    }
    assert all(item["declaration_module"] == "CosmosDB" for item in entries)
    assert all(item["rhs_exact_finite_literal"] is True for item in entries)
    assert all(item["dependency_path"] for item in entries)
