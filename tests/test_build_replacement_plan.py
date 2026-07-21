from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_replacement_plan.py"
OUTPUT = ROOT / "registry" / "replacement-plan-v1.yaml"


def load_module():
    spec = importlib.util.spec_from_file_location("replacement_plan", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_replacement_plan_matches_audits_and_preserves_quotas() -> None:
    module = load_module()
    expected = module.build(generated_at="2026-07-21")
    assert yaml.safe_load(OUTPUT.read_text()) == expected
    assert expected["summary"] == {
        "replacement_slots": 17,
        "completed_prior_replacements": 9,
        "assigned_for_import": 0,
        "open_source_search_required": 17,
        "open_by_category": {
            "byzantine_agreement_broadcast": 3,
            "concurrent_data_structures": 1,
            "election_membership_clocks_snapshots_termination": 2,
            "memory_reclamation": 1,
            "reconfiguration_topology_coordination": 1,
            "transactions_storage_replication_consistency": 3,
            "weak_memory": 6,
        },
    }
    assigned = [item for item in expected["slots"] if item["replacement"]]
    assert len({item["replacement"]["candidate_id"] for item in assigned}) == 0
    assert all(
        item["category"]
        == module.accepted_candidates(item["replacement"]["source_audit"])[
            item["replacement"]["candidate_id"]
        ]["category"]
        for item in assigned
    )
