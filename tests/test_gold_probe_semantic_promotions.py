from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import yaml

from tla_agent_bench.breadth import validate_breadth_task
from tla_agent_bench.breadth_semantic import ObservableSemanticContract
from tla_agent_bench.io import load_model


ROOT = Path(__file__).resolve().parents[1]
AUDIT_PATH = ROOT / "registry/contract-scaffolding-audit.yaml"
REPORT_PATH = (
    ROOT / "registry/declared-surface-gold-probe-smallest10.json"
)
PROBE_SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
SURFACE_SCRIPT = ROOT / "scripts/build_contract_scaffolding_audit.py"
TASK_IDS = [
    "kayadb-wal-crash-recovery",
    "btree-key-value-store-core",
    "asyncio-lock-cancel-holder-bug",
]


def load_script(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def records(path: Path) -> dict[str, dict]:
    if path.suffix == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
    else:
        payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    return {record["task_id"]: record for record in payload["tasks"]}


def test_promoted_contracts_equal_complete_audited_source_declarations() -> None:
    audit = records(AUDIT_PATH)
    surface = load_script("surface_audit_for_promotion", SURFACE_SCRIPT)

    for task_id in TASK_IDS:
        package = ROOT / "breadth-tasks" / task_id
        task, validation = validate_breadth_task(package / "breadth-task.yaml")
        contract = load_model(
            package / "semantic-contract.yaml", ObservableSemanticContract
        )
        source = (ROOT / audit[task_id]["root"]["local_path"]).read_bytes()
        parsed = surface.parse_top_level_surface(source)

        assert task.task_id == task_id
        assert validation["prompt_verified"] is True
        assert parsed["supported"] is True
        assert contract.oracle_module == parsed["module_name"]
        assert contract.constants == parsed["constants"]
        assert contract.variables == parsed["variables"]
        assert contract.oracle_state_constraint is None
        assert contract.candidate_state_constraint is None


def test_promoted_scopes_are_exact_committed_probe_constant_extractions() -> None:
    report = records(REPORT_PATH)

    for task_id in TASK_IDS:
        package = ROOT / "breadth-tasks" / task_id
        scope = (package / "semantic-small.cfg").read_text(encoding="utf-8")

        assert scope.strip() == report[task_id]["scope"]["constants_only"]
        assert "SPECIFICATION Spec" not in scope
        assert "\nINVARIANT" not in scope
        assert "\nPROPERTY " not in scope


def test_promoted_gold_is_an_exact_reversible_header_only_rename() -> None:
    audit = records(AUDIT_PATH)
    probe = load_script("gold_probe_for_promotion", PROBE_SCRIPT)

    for task_id in TASK_IDS:
        root = audit[task_id]["root"]
        source = (ROOT / root["local_path"]).read_bytes()
        candidate, evidence = probe.verified_header_rename(
            source, root["module_name"]
        )

        assert probe.sha256(source) == root["sha256"]
        assert evidence["source_sha256"] == root["sha256"]
        assert evidence["reversible_header_only"] is True
        assert candidate != source


def test_committed_probe_evidence_passes_both_directions_but_not_officially() -> None:
    report_payload = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    report = records(REPORT_PATH)

    assert report_payload["diagnostic_only"] is True
    assert report_payload["official_pass"] is None
    for task_id in TASK_IDS:
        evidence = report[task_id]
        assert evidence["classification"] == "pass"
        assert evidence["semantic_pass"] is True
        assert evidence["semantic_equivalence_assessed"] is True
        assert evidence["official_pass"] is None
        assert {
            direction["verdict"]
            for direction in evidence["directions"].values()
        } == {"pass"}
