from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "byzantine-paxos-vote-proof"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
SCRIPT = ROOT / "scripts" / "audit_byzantine_paxos_voteproof_properties.py"
AUDIT = PACKAGE / "candidate-property-robustness-audit.json"


def load_audit() -> dict:
    value = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert isinstance(value, dict)
    return value


def test_voteproof_property_audit_is_deterministic() -> None:
    subprocess.run(
        [sys.executable, str(SCRIPT), "--check"],
        cwd=ROOT,
        check=True,
    )


def test_voteproof_exact_candidate_passes_only_upstream_configured_properties() -> None:
    audit = load_audit()
    assert audit["task_id"] == TASK_ID
    assert audit["diagnostic_only"] is True
    assert audit["official_pass"] is None
    assert audit["claims"] == {
        "calibration_acceptance": None,
        "official_pass": None,
        "unbounded_correctness": False,
    }
    configured = audit["configured_candidate"]
    assert configured["source_candidate_result_match"] is True
    assert configured["source_candidate_projected_graph_match"] is True
    assert configured["invariant_gate"] == "pass"
    assert configured["refinement_property_gate"] == "pass"
    assert configured["liveness_gate"] == (
        "not_applicable_no_upstream_liveness_property"
    )
    assert configured["source"] == configured["candidate"]
    assert configured["candidate"] == {
        "all_configured_properties_pass": True,
        "complete_exhaustive_search": True,
        "configured_invariants": ["TypeOK", "VInv1", "VInv2", "VInv3", "VInv4"],
        "configured_specification": "Spec",
        "configured_temporal_properties": ["Refines"],
        "distinct_states": 6962,
        "exit_code": 0,
        "search_depth": 14,
        "states_generated": 318877,
        "states_left_on_queue": 0,
    }


def test_voteproof_open_gates_remain_fail_closed() -> None:
    audit = load_audit()
    assert audit["action_reachability"] == {
        "gate": "pending",
        "invented_action_mapping": False,
        "reason": (
            "The pinned TLC coverage report does not expose the parameterized "
            "acceptor operator as a named action counter."
        ),
    }
    assert audit["robustness"] == {
        "alternate_upstream_finite_scope_available": False,
        "derived_scope_created": False,
        "gate": "pending",
        "participant_or_value_permutations_checked": 0,
    }
    assert audit["source_negative_controls"] == {
        "gate": "pending",
        "invented_mutants_created": False,
        "source_authored_mutants_or_bad_variants_available": False,
    }


def test_voteproof_property_provenance_hashes_are_current() -> None:
    audit = load_audit()
    for label, reference in audit["provenance"].items():
        if label == "toolchain":
            continue
        path = ROOT / reference["path"]
        assert path.is_file() and not path.is_symlink()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == reference["sha256"]
    assert audit["provenance"]["toolchain"] == {
        "docker_image": (
            "sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27"
        ),
        "docker_image_id": (
            "sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27"
        ),
        "fingerprint_polynomial_index": 0,
        "network": "none",
        "seed": 20260722,
        "tla_tools_sha256": (
            "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
        ),
        "tla_tools_version": "1.7.4",
        "workers": 1,
    }
