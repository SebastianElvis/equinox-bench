from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "src/tla_dataset_curator/evidence/generate_minimalstdlib_skiplist_source_mutants.py"
PACKAGE = ROOT / "dataset/tasks/minimalstdlib-lockfree-skiplist-reclamation"
SUITE = PACKAGE / "source-mutant-suite.json"
EXACT = PACKAGE / "projected-trace-basis.json"


def load_generator():
    spec = importlib.util.spec_from_file_location("minimalstdlib_skiplist_mutants", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_skiplist_mutation_enumeration_is_small_and_deterministic() -> None:
    module = load_generator()
    source = module.SOURCE.read_text(encoding="utf-8")
    mutations = module.enumerate_mutations(source)
    assert len(mutations) >= 12
    assert mutations == module.enumerate_mutations(source)
    assert len({item.mutation_id for item in mutations}) == len(mutations)
    assert {item.mutation_type for item in mutations} >= {
        "strict_upper_boundary",
        "positive_increment_delta",
        "membership_negation",
        "set_union_to_difference",
    }
    for mutation in mutations:
        changed = module.apply_mutation(source, mutation)
        assert changed != source
        assert changed[: mutation.start] == source[: mutation.start]
        suffix = mutation.start + len(mutation.replacement)
        original_suffix = mutation.start + len(mutation.original)
        assert changed[suffix:] == source[original_suffix:]


def test_committed_skiplist_mutants_have_reachable_edge_evidence() -> None:
    module = load_generator()
    suite = json.loads(SUITE.read_text(encoding="utf-8"))
    exact = json.loads(EXACT.read_text(encoding="utf-8"))["projected_graph"]
    source_path = ROOT / suite["provenance"]["source_path"]
    config_path = ROOT / suite["finite_scope"]["config_path"]
    source_bytes = source_path.read_bytes()
    source = source_bytes.decode("utf-8")
    mutations = {item.mutation_id: item for item in module.enumerate_mutations(source)}
    exact_edges = {
        (item["from_state_id"], item["action"], item["to_state_id"])
        for item in exact["edges"]
    }

    assert suite["task_id"] == module.TASK_ID
    assert suite["artifact_kind"] == "source_derived_projected_mutant_suite"
    assert suite["official_pass"] is None
    assert suite["diagnostic_only"] is True
    assert suite["generation"]["retained_mutants"] == 12
    assert len(suite["mutants"]) == 12
    assert suite["generation"]["mutated_sources_persisted"] is False
    assert suite["generation"]["invented_protocol_transitions"] is False
    assert suite["generation"]["invented_finite_scope"] is False
    assert suite["finite_scope"]["unchanged_from_exact_graph"] is True
    assert suite["limits"]["network"] == "none"
    assert suite["limits"]["fail_closed"] is True
    assert suite["limits"]["retained_mutant_validation_timeout_seconds"] == 120
    assert suite["provenance"]["docker_image_id"] == module.PINNED_IMAGE_ID
    assert suite["provenance"]["tla_tools_version"] == "1.7.4"
    assert suite["provenance"]["tlc_dump_mode"] == "dot,actionlabels_without_periodic_snapshot"
    assert hashlib.sha256(source_bytes).hexdigest() == suite["provenance"]["source_sha256"]
    assert hashlib.sha256(config_path.read_bytes()).hexdigest() == suite["finite_scope"]["config_sha256"]
    assert hashlib.sha256(EXACT.read_bytes()).hexdigest() == suite["provenance"]["exact_projected_graph_sha256"]

    mutated_hashes: set[str] = set()
    directions: Counter[str] = Counter()
    for mutant in suite["mutants"]:
        mutation = mutations[mutant["mutation"]["mutation_id"]]
        mutated = module.apply_mutation(source, mutation).encode("utf-8")
        mutated_hash = hashlib.sha256(mutated).hexdigest()
        assert mutated_hash == mutant["mutation"]["mutated_source_sha256"]
        mutated_hashes.add(mutated_hash)
        assert mutant["execution"]["states_generated"] > 0
        assert mutant["execution"]["distinct_states"] > 0
        assert mutant["execution"]["search_depth"] > 0

        witness = mutant["distinguishing_witness"]
        directions[witness["direction"]] += 1
        difference = witness["designated_difference"]
        edge = (
            difference["from_state_id"],
            difference["action"],
            difference["to_state_id"],
        )
        assert difference["kind"] == "edge"
        assert difference["present_in_exact"] == (edge in exact_edges)
        assert difference["present_in_exact"] != difference["present_in_mutant"]
        steps = witness["trace"]["steps"]
        designated = steps[difference["step_index"]]
        assert (designated["from_state_id"], designated["action"], designated["to_state_id"]) == edge
        assert witness["trace"]["initial_state_id"] == steps[0]["from_state_id"]
        assert all(
            left["to_state_id"] == right["from_state_id"]
            for left, right in zip(steps, steps[1:])
        )

    assert len(mutated_hashes) == 12
    assert directions == {
        "mutant_accepts_oracle_invalid_edge": 9,
        "mutant_rejects_oracle_valid_edge": 3,
    }
    assert not list(PACKAGE.glob("*mutant*.tla"))


def test_skiplist_mutant_suite_records_all_fail_closed_rejections() -> None:
    suite = json.loads(SUITE.read_text(encoding="utf-8"))
    rejected = suite["generation"]["rejected_before_target"]
    assert len(rejected) == 7
    assert len({item["mutation_id"] for item in rejected}) == len(rejected)
    assert {item["reason"] for item in rejected} == {
        "mutant projected graph is equivalent to the exact graph"
    }
    assert suite["claims"] == {
        "all_retained_mutants_exhausted": True,
        "all_retained_mutants_non_equivalent_in_bounded_projection": True,
        "every_designated_difference_machine_checked": True,
        "official_benchmark_pass": None,
        "unbounded_non_equivalence": False,
    }
