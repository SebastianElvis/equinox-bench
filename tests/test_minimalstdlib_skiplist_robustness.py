from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "minimalstdlib-lockfree-skiplist-reclamation"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
SCRIPT = ROOT / "scripts/build_minimalstdlib_skiplist_robustness.py"
EVIDENCE = PACKAGE / "robustness-evidence.json"


def load_generator():
    spec = importlib.util.spec_from_file_location("skiplist_robustness", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_exact_candidate_passes_all_five_unchanged_upstream_configs() -> None:
    payload = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    check = payload["multiple_upstream_configuration_check"]
    assert check["state"] == "pass"
    assert check["config_count"] == len(check["results"]) == 5
    assert {item["distinct_states"] for item in check["results"]} == {
        14,
        469,
        12487,
        1011937,
    }
    assert all(item["source_candidate_graph_and_coverage_match"] for item in check["results"])
    assert payload["claims"]["exact_candidate_passes_all_pinned_upstream_configs"] is True


def test_key_swap_fails_closed_on_source_defined_initial_choice() -> None:
    payload = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    keys = payload["permutation_checks"]["keys"]
    assert keys["state"] == "fail"
    assert keys["source_initial_choice"] == {
        "lines": [110, 125],
        "occurrences": 2,
        "text": "opKey = [t \\in Threads |-> CHOOSE k \\in Keys : TRUE]",
    }
    assert keys["proof"]["transformation_involution"] == "pass"
    assert keys["proof"]["missing_transformed_state_count"] == 1
    assert keys["proof"]["state_bijection"] == "fail"
    assert keys["proof"]["initial_state_set_preserved"] == "fail"
    assert payload["claims"]["bounded_key_permutation_automorphism"] is False
    assert payload["claims"]["full_robustness_gate"] is False


def test_thread_and_cpu_permutation_limits_are_explicit() -> None:
    payload = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    checks = payload["permutation_checks"]
    assert checks["threads"]["state"] == "not_machine_checked"
    assert checks["threads"]["applicable_config"].endswith(
        "LockfreeSkiplist_interrupt_reentrancy.cfg"
    )
    assert checks["cpus"]["state"] == "not_applicable"
    assert all(
        scope["scope"]["Cpus"] == [1] for scope in payload["scope_inventory"]
    )
    assert payload["official_pass"] is None


def test_robustness_provenance_and_generator_are_current() -> None:
    payload = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    for reference in payload["provenance"].values():
        path = ROOT / reference["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == reference["sha256"]
    subprocess.run([sys.executable, str(SCRIPT), "--check"], cwd=ROOT, check=True)


def test_key_proof_rejects_non_scope_state_value() -> None:
    module = load_generator()
    basis = module.load_json(PACKAGE / "projected-trace-basis.json")
    broken = deepcopy(basis)
    broken["projected_graph"]["states"][0]["values"]["present"] = "{3}"
    with pytest.raises(ValueError, match="unexpected exact-scope key set"):
        module.prove_key_graph_symmetry(broken)
