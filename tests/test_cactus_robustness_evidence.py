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
SCRIPT = ROOT / "scripts/build_cactus_robustness_evidence.py"
EVIDENCE = ROOT / "breadth-tasks/cactus-double-buffer/robustness-evidence.json"


def load_generator():
    spec = importlib.util.spec_from_file_location("cactus_robustness_generator", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_cactus_slot_permutation_is_exact_action_preserving_automorphism() -> None:
    payload = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    assert payload["task_id"] == "cactus-double-buffer"
    assert payload["diagnostic_only"] is True
    assert payload["official_pass"] is None
    assert set(payload["checks"].values()) == {"pass"}
    assert payload["proof"] == {
        "action_count": 12,
        "edge_count": 9024,
        "fixed_state_count": 0,
        "initial_state_count": 2,
        "state_count": 4904,
        "state_map_sha256": payload["proof"]["state_map_sha256"],
        "swapped_state_pair_count": 2452,
        "transformed_edge_set_sha256": payload["proof"]["transformed_edge_set_sha256"],
    }
    assert len(payload["proof"]["state_map_sha256"]) == 64
    assert len(payload["proof"]["transformed_edge_set_sha256"]) == 64
    assert payload["claims"]["bounded_slot_permutation_automorphism"] is True
    assert payload["claims"]["full_robustness_gate"] is False


def test_cactus_robustness_remains_fail_closed_without_alternate_config() -> None:
    payload = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    config = payload["configuration_robustness"]
    assert config["state"] == "incomplete"
    assert config["full_constant_and_configuration_gate_complete"] is False
    assert config["alternate_upstream_config_exists_in_pinned_import"] is False
    assert config["imported_upstream_configs"] == [
        "upstream/tla/double_buffer/original/double_buffer.cfg"
    ]
    assert payload["claims"]["alternate_constant_or_configuration_robustness"] is False
    assert payload["claims"]["official_benchmark_pass"] is None


def test_cactus_robustness_provenance_hashes_and_generator_are_current() -> None:
    payload = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    for reference in payload["provenance"].values():
        path = ROOT / reference["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == reference["sha256"]
    subprocess.run([sys.executable, str(SCRIPT), "--check"], cwd=ROOT, check=True)


def test_cactus_robustness_rejects_a_graph_not_closed_under_slot_swap() -> None:
    module = load_generator()
    basis = module.load_basis()
    broken = deepcopy(basis)
    broken["projected_graph"]["states"][0]["values"]["kStartingIdx"] = "1"
    with pytest.raises(ValueError):
        module.prove_automorphism(broken)
