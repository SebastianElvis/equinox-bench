from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
from copy import deepcopy
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_cactus_candidate_safety_audit.py"
PACKAGE = ROOT / "breadth-tasks/cactus-double-buffer"
REPORT = PACKAGE / "candidate-safety-audit.json"


def load_calibration_builder():
    path = ROOT / "scripts/build_calibration_evidence.py"
    spec = importlib.util.spec_from_file_location("build_calibration_evidence_safety_test", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_candidate_safety_audit_reproduces_exactly() -> None:
    subprocess.run(
        ["uv", "run", "python", str(SCRIPT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_candidate_safety_uses_only_pinned_source_assertions_and_scope() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    identity = json.loads((PACKAGE / "exact-source-identity.json").read_text())
    upstream = json.loads((PACKAGE / "upstream-assertion-coverage.json").read_text())
    generation = report["generation"]
    assert generation == {
        "candidate_change": "module_header_double_buffer_to_Solution_only",
        "config_bytes_modified": False,
        "constants_or_scope_added": False,
        "generator": "scripts/run_cactus_candidate_safety_audit.py",
        "protocol_semantics_added": False,
        "safety_predicates_added": False,
    }
    assert report["inputs"]["config"]["sha256"] == sha256(
        PACKAGE / "upstream/tla/double_buffer/original/double_buffer.cfg"
    )
    assert report["inputs"]["candidate_sha256"] == identity["tasks"][0][
        "header_rename"
    ]["candidate_sha256"]
    assert report["execution"]["complete_exhaustive_search"] is True
    assert {
        key: report["execution"][key]
        for key in ("states_generated", "distinct_states", "depth")
    } == {
        key: upstream["execution"][key]
        for key in ("states_generated", "distinct_states", "depth")
    }
    assert report["assertions"] == [
        {**item, "module": "Solution"} for item in upstream["assertions"]
    ]
    assert report["result"] == {
        "all_pinned_upstream_assertions_exercised": True,
        "all_pinned_upstream_assertions_preserved": True,
        "graph_matches_unchanged_upstream": True,
        "no_assertion_violation_in_complete_graph": True,
        "passed": True,
    }
    assert report["claims"] == {
        "official_pass": None,
        "calibration_acceptance": None,
    }


def test_calibration_builder_accepts_exact_candidate_safety_audit() -> None:
    module = load_calibration_builder()
    passed, evidence = module.validate_candidate_safety_audit(
        "cactus-double-buffer",
        REPORT,
        PACKAGE / "exact-source-identity.json",
        PACKAGE / "upstream-assertion-coverage.json",
    )
    assert passed is True
    assert evidence["graph"] == {
        "states_generated": 9026,
        "distinct_states": 4904,
        "depth": 48,
    }
    assert len(evidence["assertions"]) == 3
    assert module.build("cactus-double-buffer")["checks"]["hidden_safety_properties"][
        "state"
    ] == "pass"


@pytest.mark.parametrize(
    "corrupt",
    [
        lambda value: value.update({"artifact_kind": "wrong"}),
        lambda value: value["generation"].update({"safety_predicates_added": True}),
        lambda value: value["execution"].update({"network": "bridge"}),
        lambda value: value["execution"].update({"distinct_states": 4903}),
        lambda value: value["assertions"][0].update({"predicate": "TRUE"}),
        lambda value: value["claims"].update({"official_pass": True}),
    ],
)
def test_calibration_builder_rejects_corrupt_candidate_safety_audit(
    monkeypatch, corrupt
) -> None:
    module = load_calibration_builder()
    payload = deepcopy(json.loads(REPORT.read_text()))
    corrupt(payload)
    original_load_json = module.load_json

    def load_json(path: Path):
        return payload if path == REPORT else original_load_json(path)

    monkeypatch.setattr(module, "load_json", load_json)
    passed, _ = module.validate_candidate_safety_audit(
        "cactus-double-buffer",
        REPORT,
        PACKAGE / "exact-source-identity.json",
        PACKAGE / "upstream-assertion-coverage.json",
    )
    assert passed is False
