from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORTS = {
    "pingcap-percolator": {
        "path": ROOT
        / "registry/declared-surface-configured-spec-percolator-alias-v1.json",
        "probe_version": "declared-surface-configured-spec-percolator-alias-v1",
        "config": "upstream/Percolator/Test1.cfg",
        "config_sha256": "50bd414f342d5d27cb9ca135f63f6cf28494a3d0c666e2819746e39ba1137072",
        "specification": "PercolatorSpec",
        "directive_line": 14,
        "source_sha256": "a7f3d8327966c5b1cb715cc80b06392f750757f28c97d9bc61e6a30fb600a114",
        "error": "undeclared root-level finite operator override: c1, c2, c3",
    },
    "cosmos-anomalies": {
        "path": ROOT
        / "registry/declared-surface-configured-spec-cosmos-alias-v1.json",
        "probe_version": "declared-surface-configured-spec-cosmos-alias-v1",
        "config": "upstream/simple-model/AnomaliesCosmosDB.cfg",
        "config_sha256": "b138ad214a2c5a545eee02689d6e003c603e851e84916f260609e64615aeabd9",
        "specification": "Spec",
        "directive_line": 1,
        "source_sha256": "a713e4fef7e8047e4adf99b02f716410886adde0ff87eeb0de4d80953c567a43",
        "error": (
            "undeclared root-level finite operator override: "
            "Checkpoints, Epochs, LogIndices"
        ),
    },
}


def _load_probe_module():
    spec = importlib.util.spec_from_file_location("configured_spec_infra", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("task_id", REPORTS)
def test_finite_operator_infrastructure_report_is_exact_and_reproducible(
    task_id: str,
) -> None:
    expected = REPORTS[task_id]
    report_path = expected["path"]
    report = json.loads(report_path.read_text(encoding="utf-8"))
    _load_probe_module().validate_report(report)

    assert report["probe_version"] == expected["probe_version"]
    assert report["official_pass"] is None
    assert report["summary"] == {
        "tasks": 1,
        "by_classification": {"infrastructure_error": 1},
    }

    task = report["tasks"][0]
    assert task["task_id"] == task_id
    assert task["classification"] == "infrastructure_error"
    assert task["directions"] == {}
    assert task["semantic_equivalence_assessed"] is None
    assert task["semantic_pass"] is None
    assert task["official_pass"] is None
    assert task["config_local_path"] == expected["config"]
    assert task["config_sha256"] == expected["config_sha256"]
    assert expected["error"] in task["error"]

    evidence = task["configured_spec_alias_evidence"]
    assert evidence["config"]["specification"] == {
        "directive_line": expected["directive_line"],
        "line": expected["directive_line"],
        "name": expected["specification"],
        "name_line": expected["directive_line"] + 1,
        "name_text": expected["specification"],
        "text": "SPECIFICATION",
    }
    assert evidence["root"]["source_sha256"] == expected["source_sha256"]
    assert evidence["operators"]["init"]["path"] == ["Init"]
    assert evidence["operators"]["next"]["path"] == ["Next"]

    subprocess.run(
        [
            str(ROOT / ".venv/bin/python"),
            str(SCRIPT),
            "--output",
            str(report_path),
            "--check",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_cosmos_module_scoped_finite_overrides_are_source_grounded() -> None:
    report = json.loads(
        REPORTS["cosmos-anomalies"]["path"].read_text(encoding="utf-8")
    )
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
