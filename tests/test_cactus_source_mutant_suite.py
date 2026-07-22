from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from copy import deepcopy
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/generate_source_mutant_suite.py"
SUITE = ROOT / "breadth-tasks/cactus-double-buffer/source-mutant-suite.json"
EXACT = ROOT / "breadth-tasks/cactus-double-buffer/projected-trace-basis.json"


def load_generator():
    spec = importlib.util.spec_from_file_location("generate_source_mutant_suite", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_calibration_builder():
    path = ROOT / "scripts/build_calibration_evidence.py"
    spec = importlib.util.spec_from_file_location("build_calibration_evidence_mutant_test", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_mutation_enumeration_is_translation_only_and_deterministic() -> None:
    module = load_generator()
    source = (ROOT / "breadth-tasks/cactus-double-buffer/upstream/tla/double_buffer/original/double_buffer.tla").read_text()
    mutations = module.enumerate_mutations(source)
    assert len(mutations) >= 12
    assert mutations == module.enumerate_mutations(source)
    assert all(mutation.line >= 1 for mutation in mutations)
    assert {mutation.mutation_type for mutation in mutations} >= {
        "boolean_literal_flip", "strict_boundary", "equality_flip", "increment_delta"
    }
    for mutation in mutations:
        changed = module.apply_mutation(source, mutation)
        assert changed != source
        assert changed.count("BEGIN TRANSLATION") == 1


def test_committed_cactus_mutants_have_machine_checked_differences() -> None:
    module = load_generator()
    suite = json.loads(SUITE.read_text())
    exact = json.loads(EXACT.read_text())["projected_graph"]
    source_path = ROOT / suite["provenance"]["source_path"]
    source_bytes = source_path.read_bytes()
    source = source_bytes.decode("utf-8")
    config = ROOT / suite["finite_scope"]["config_path"]
    assert hashlib.sha256(source_bytes).hexdigest() == suite["provenance"]["source_sha256"]
    assert hashlib.sha256(config.read_bytes()).hexdigest() == suite["finite_scope"]["config_sha256"]
    assert hashlib.sha256(EXACT.read_bytes()).hexdigest() == suite["provenance"]["exact_projected_graph_sha256"]
    enumerated = {item.mutation_id: item for item in module.enumerate_mutations(source)}
    exact_edges = {
        (item["from_state_id"], item["action"], item["to_state_id"])
        for item in exact["edges"]
    }
    assert suite["task_id"] == "cactus-double-buffer"
    assert suite["generation"]["retained_mutants"] >= 12
    assert suite["finite_scope"]["unchanged_from_exact_graph"] is True
    assert suite["generation"]["mutated_sources_persisted"] is False
    assert len({item["mutation"]["mutated_source_sha256"] for item in suite["mutants"]}) == len(suite["mutants"])
    for mutant in suite["mutants"]:
        mutation = enumerated[mutant["mutation"]["mutation_id"]]
        mutated_source = module.apply_mutation(source, mutation).encode("utf-8")
        assert hashlib.sha256(mutated_source).hexdigest() == mutant["mutation"]["mutated_source_sha256"]
        assert mutant["execution"]["distinct_states"] > 0
        witness = mutant["distinguishing_witness"]
        difference = witness["designated_difference"]
        assert difference["kind"] == "edge"
        edge = (difference["from_state_id"], difference["action"], difference["to_state_id"])
        assert difference["present_in_exact"] == (edge in exact_edges)
        assert difference["present_in_exact"] != difference["present_in_mutant"]
        steps = witness["trace"]["steps"]
        assert steps[difference["step_index"]]["from_state_id"] == edge[0]
        assert steps[difference["step_index"]]["action"] == edge[1]
        assert steps[difference["step_index"]]["to_state_id"] == edge[2]
        assert witness["trace"]["initial_state_id"] == steps[0]["from_state_id"]
        assert all(left["to_state_id"] == right["from_state_id"] for left, right in zip(steps, steps[1:]))


def test_calibration_builder_binds_all_twelve_cactus_mutants() -> None:
    module = load_calibration_builder()
    passed, evidence = module.validate_source_mutant_suite(
        "cactus-double-buffer",
        SUITE,
        ROOT / "breadth-tasks/cactus-double-buffer/semantic-small.cfg",
        ROOT / "breadth-tasks/cactus-double-buffer/semantic-contract.yaml",
    )
    assert passed is True
    assert evidence["retained_mutant_count"] == 12
    assert evidence["mutation_type_counts"] == {
        "boolean_literal_flip": 7,
        "increment_delta": 3,
        "strict_boundary": 2,
    }
    assert evidence["witness_direction_counts"] == {
        "mutant_accepts_oracle_invalid_edge": 11,
        "mutant_rejects_oracle_valid_edge": 1,
    }
    assert len(evidence["machine_distinguishing_witnesses"]) == 12
    dossier = module.build("cactus-double-buffer")
    assert dossier["checks"]["protocol_mutant_discrimination"]["state"] == "pass"
    assert "protocol_mutant_discrimination" not in dossier["summary"]["missing_or_partial_checks"]


@pytest.mark.parametrize(
    "corrupt",
    [
        lambda value: value.update({"artifact_kind": "wrong"}),
        lambda value: value["generation"].update({"mutated_sources_persisted": True}),
        lambda value: value["claims"].update({"all_retained_mutants_exhausted": False}),
        lambda value: value["finite_scope"].update({"config_sha256": "0" * 64}),
        lambda value: value["mutants"][0]["distinguishing_witness"]["designated_difference"].update(
            {"present_in_exact": True}
        ),
    ],
)
def test_calibration_builder_rejects_corrupt_mutant_evidence(monkeypatch, corrupt) -> None:
    module = load_calibration_builder()
    payload = deepcopy(json.loads(SUITE.read_text()))
    corrupt(payload)
    original_load_json = module.load_json

    def load_json(path: Path):
        return payload if path == SUITE else original_load_json(path)

    monkeypatch.setattr(module, "load_json", load_json)
    passed, _ = module.validate_source_mutant_suite(
        "cactus-double-buffer",
        SUITE,
        ROOT / "breadth-tasks/cactus-double-buffer/semantic-small.cfg",
        ROOT / "breadth-tasks/cactus-double-buffer/semantic-contract.yaml",
    )
    assert passed is False
