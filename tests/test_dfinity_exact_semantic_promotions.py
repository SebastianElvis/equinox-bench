from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.task_semantic import ObservableSemanticContract


ROOT = Path(__file__).resolve().parents[1]
REPORT_V1 = ROOT / "registry/declared-surface-explicit-dfinity-two-v1.json"
REPORT_V2 = ROOT / "registry/declared-surface-explicit-dfinity-two-v2.json"
EXPECTED = {
    "dfinity-file-based-lease": (343211, 49030, 19),
    "dfinity-sns-swap": (1544728, 180369, 41),
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_failed_preflight_and_repaired_identity_reports_are_frozen() -> None:
    assert _sha256(REPORT_V1) == (
        "e56b9f13929cdc66ccd362ce2cc7e0fdeaa5d413a1c322f3e0896cf4c3fa3d54"
    )
    assert _sha256(REPORT_V2) == (
        "68b7eaa2f0afa18d0638ac57ab8d4002b4f7f06915f99c398b99cd98612a28e7"
    )
    first = json.loads(REPORT_V1.read_text(encoding="utf-8"))
    second = json.loads(REPORT_V2.read_text(encoding="utf-8"))
    assert first["summary"]["by_classification"] == {"infrastructure_error": 2}
    assert second["summary"]["by_classification"] == {"pass": 2}
    assert second["selection"]["explicit_task_ids"] == sorted(EXPECTED)


def test_promoted_dfinity_contracts_match_exact_passing_scopes() -> None:
    records = {
        task["task_id"]: task
        for task in json.loads(REPORT_V2.read_text(encoding="utf-8"))["tasks"]
    }
    for task_id, counts in EXPECTED.items():
        package = ROOT / "tasks" / task_id
        _, validation = validate_intake_task(package / "task.yaml")
        contract = ObservableSemanticContract.model_validate(
            yaml.safe_load(
                (package / "semantic-contract.yaml").read_text(encoding="utf-8")
            )
        )
        record = records[task_id]
        assert validation["valid"] is True
        assert contract.constants == record["constants"]
        assert contract.variables == record["variables"]
        assert (package / "semantic-small.cfg").read_text(encoding="utf-8").strip() == (
            record["scope"]["constants_only"].strip()
        )
        assert record["classification"] == "pass"
        assert all(
            (
                direction["states_generated"],
                direction["distinct_states"],
                direction["depth"],
            )
            == counts
            for direction in record["directions"].values()
        )


def test_recovered_functions_module_is_exact_and_declared() -> None:
    expected_hash = "f011ab68a14e2c7f5af19c69a7d9005a4dbb8b953653c9d10c590c28b4837c20"
    for task_id in EXPECTED:
        package = ROOT / "tasks" / task_id
        module = package / "upstream/tla/ledger-archive/Functions.tla"
        manifest = yaml.safe_load(
            (package / "task.yaml").read_text(encoding="utf-8")
        )
        assert _sha256(module) == expected_hash
        assert any(
            item["upstream_path"] == "tla/ledger-archive/Functions.tla"
            and item["sha256"] == expected_hash
            for item in manifest["local_files"]
        )
