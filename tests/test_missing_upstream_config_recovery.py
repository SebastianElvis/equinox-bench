from __future__ import annotations

import hashlib
from pathlib import Path

import jsonschema
import yaml

from tla_agent_bench.breadth import validate_breadth_task


ROOT = Path(__file__).resolve().parents[1]
AUDIT_PATH = ROOT / "registry/missing-upstream-config-recovery-v1.yaml"
INPUT_PATH = ROOT / "registry/next-semantic-binding-audit.yaml"
SCHEMA_PATH = ROOT / "docs/curation/finite-evaluation-artifacts.schema.yaml"

RECOVERED = {
    "cometbft-light-client-detection",
    "cometbft-light-client-verification",
    "cometbft-light-client-accountability",
    "cometbft-proposer-based-timestamp",
    "zookeeper-zab",
}
NEGATIVE = {
    "cometbft-light-client-supervisor",
    "cometbft-light-client-attacks",
    "zookeeper-fast-leader-election",
    "zookeeper-system-3-7",
    "alpha-memory-barrier",
    "alpha-memory-full",
    "alpha-memory-llsc",
    "alpha-memory-llsc-barrier",
    "alpha-memory-load-store",
    "wildfire-cache-coherence",
}


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_historical_audit_covers_the_current_blocked_set() -> None:
    source = _load(INPUT_PATH)
    blocked = {
        task["task_id"]
        for task in source["tasks"]
        if task["group"] == "blocked_missing_upstream_config"
    }
    audit = _load(AUDIT_PATH)
    recovered = {item["task_id"] for item in audit["recoveries"]}
    negative = {item["task_id"] for item in audit["negative_audit"]}

    # Replaced tasks leave the live binding queue, but remain in this frozen
    # historical audit. Every current blocker must still have an audit result.
    assert blocked <= RECOVERED | NEGATIVE
    assert recovered == RECOVERED
    assert negative == NEGATIVE
    assert recovered.isdisjoint(negative)
    assert audit["summary"] == {
        "tasks_audited": 15,
        "recovered_finite_evidence": 5,
        "recovered_model_checker_modules": 4,
        "recovered_documented_assignments": 1,
        "no_matching_finite_evidence": 10,
        "sany_clean_recovered_modules": 3,
        "tlc_semantic_passes": 0,
    }


def test_recovered_dossiers_and_manifests_are_hash_closed() -> None:
    schema = _load(SCHEMA_PATH)
    for task_id in sorted(RECOVERED):
        package = ROOT / "breadth-tasks" / task_id
        _, validation = validate_breadth_task(package / "breadth-task.yaml")
        assert validation["valid"] is True

        dossier = _load(package / "finite-evaluation-dossier.yaml")
        jsonschema.Draft202012Validator(schema).validate(dossier)
        assert dossier["task_id"] == task_id
        for evidence in dossier["evidence_files"]:
            evidence_path = ROOT / evidence["path"]
            assert evidence_path.is_file()
            assert _sha256(evidence_path) == evidence["sha256"]


def test_recovered_artifacts_are_exactly_linked_and_not_promoted() -> None:
    audit = _load(AUDIT_PATH)
    for item in audit["recoveries"]:
        assert item["url"].startswith("https://")
        assert len(item["sha256"]) == 64
        package = ROOT / "breadth-tasks" / item["task_id"]
        assert not (package / "semantic-contract.yaml").exists()

    by_id = {item["task_id"]: item for item in audit["recoveries"]}
    assert by_id["cometbft-light-client-detection"]["sany"] == "pass"
    assert by_id["cometbft-light-client-verification"]["sany"] == "pass"
    assert by_id["cometbft-light-client-accountability"]["sany"] == "pass"
    assert (
        by_id["cometbft-proposer-based-timestamp"]["sany"]
        == "unsupported_apalache_builtin"
    )


def test_negative_audit_does_not_smuggle_adjacent_semantics() -> None:
    audit = _load(AUDIT_PATH)
    by_id = {item["task_id"]: item for item in audit["negative_audit"]}
    attacks = by_id["cometbft-light-client-attacks"]
    assert attacks["result"] == "adjacent_artifact_semantic_mismatch"
    assert "pure LCVerificationApi_003_draft API" in attacks["reason"]

    for task_id in sorted(NEGATIVE):
        manifest = _load(
            ROOT / "breadth-tasks" / task_id / "breadth-task.yaml"
        )
        assert manifest["source"]["configs"] == []
        assert not (
            ROOT / "breadth-tasks" / task_id / "finite-evaluation-dossier.yaml"
        ).exists()
