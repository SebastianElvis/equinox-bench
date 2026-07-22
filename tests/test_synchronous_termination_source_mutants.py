from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/generate_synchronous_termination_source_mutants.py"
PACKAGE = ROOT / "breadth-tasks/synchronous-termination-abstraction"
SUITE = PACKAGE / "source-mutant-suite.json"


def load_generator():
    spec = importlib.util.spec_from_file_location("sync_termination_mutants", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_mutation_catalog_is_deterministic_and_one_token_anchored() -> None:
    module = load_generator()
    source = module.SOURCE.read_text(encoding="utf-8")
    assert len(module.MUTATIONS) >= 12
    assert len({item.mutation_id for item in module.MUTATIONS}) == len(module.MUTATIONS)
    for mutation in module.MUTATIONS:
        changed, start = module.apply_mutation(source, mutation)
        assert changed != source
        assert changed[:start] == source[:start]
        assert changed[
            start + len(mutation.replacement) :
        ] == source[start + len(mutation.token) :]
        assert "\n" not in mutation.token
        assert "\n" not in mutation.replacement


def test_retained_mutants_have_machine_edge_witnesses_and_exact_scope() -> None:
    module = load_generator()
    suite = json.loads(SUITE.read_text(encoding="utf-8"))
    source = module.SOURCE.read_text(encoding="utf-8")
    by_id = {item.mutation_id: item for item in module.MUTATIONS}
    assert suite["task_id"] == module.TASK_ID
    assert suite["diagnostic_only"] is True
    assert suite["official_pass"] is None
    assert suite["generation"]["retained_mutants"] == 12
    assert len(suite["mutants"]) == 12
    assert suite["generation"]["mutated_sources_persisted"] is False
    assert suite["generation"]["invented_protocol_semantics"] is False
    assert suite["generation"]["invented_finite_scope"] is False
    assert suite["finite_scope"]["constant_assignment"] == "N = 7"
    assert suite["finite_scope"]["unchanged"] is True
    assert hashlib.sha256(module.CONFIG.read_bytes()).hexdigest() == suite[
        "finite_scope"
    ]["upstream_config_sha256"]

    directions: Counter[str] = Counter()
    config_verdicts: Counter[str] = Counter()
    mutated_hashes = set()
    for mutant in suite["mutants"]:
        mutation = by_id[mutant["mutation"]["mutation_id"]]
        mutated, start = module.apply_mutation(source, mutation)
        assert mutant["mutation"]["source_line"] == source.count("\n", 0, start) + 1
        digest = hashlib.sha256(mutated.encode()).hexdigest()
        assert digest == mutant["mutation"]["mutated_source_sha256"]
        mutated_hashes.add(digest)
        witness = mutant["distinguishing_witness"]
        difference = witness["designated_difference"]
        assert difference["kind"] == "edge"
        assert difference["present_in_exact"] != difference["present_in_mutant"]
        steps = witness["trace"]["steps"]
        assert steps
        assert steps[difference["step_index"]] == {
            "action": difference["action"],
            "from_state_id": difference["from_state_id"],
            "post": steps[difference["step_index"]]["post"],
            "to_state_id": difference["to_state_id"],
        }
        assert witness["trace"]["initial_state_id"] == steps[0]["from_state_id"]
        assert all(
            left["to_state_id"] == right["from_state_id"]
            for left, right in zip(steps, steps[1:])
        )
        directions[witness["direction"]] += 1
        config_verdicts[mutant["unchanged_upstream_config_execution"]["verdict"]] += 1

    assert len(mutated_hashes) == 12
    assert directions == {
        "mutant_accepts_oracle_invalid_edge": 9,
        "mutant_rejects_oracle_valid_edge": 3,
    }
    assert config_verdicts == {
        "pass_exhausted": 9,
        "invariant_counterexample": 2,
        "temporal_counterexample": 1,
    }
    assert not list(PACKAGE.glob("*mutant*.tla"))


def test_suite_provenance_and_claims_are_fail_closed() -> None:
    suite = json.loads(SUITE.read_text(encoding="utf-8"))
    provenance = suite["provenance"]
    for path_key, hash_key in (
        ("source_path", "source_sha256"),
        ("semantic_contract_path", "semantic_contract_sha256"),
        ("generator_path", "generator_sha256"),
    ):
        path = ROOT / provenance[path_key]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == provenance[hash_key]
    assert provenance["docker_image_id"].startswith("sha256:")
    assert provenance["tla_tools_version"] == "1.7.4"
    assert suite["claims"] == {
        "all_retained_mutants_have_machine_generated_edge_witnesses": True,
        "all_retained_mutants_non_equivalent_in_bounded_projection": True,
        "all_retained_mutants_ran_under_unchanged_upstream_config": True,
        "official_benchmark_pass": None,
        "unbounded_non_equivalence": False,
    }


def test_mutant_suite_reproduces_exactly() -> None:
    subprocess.run([sys.executable, str(SCRIPT), "--check"], cwd=ROOT, check=True)
