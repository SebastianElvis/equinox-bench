from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import yaml

from tla_agent_bench.breadth_semantic import ObservableSemanticContract


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
TASK = ROOT / "breadth-tasks/tlaplus-nano-blockchain-small"


def _probe_module():
    spec = importlib.util.spec_from_file_location("config_binding_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _nano_probe(module):
    source = TASK / "upstream/specifications/NanoBlockchain/MCNano.tla"
    config = TASK / "upstream/specifications/NanoBlockchain/MCNanoSmall.cfg"
    probe = {
        "task_id": "tlaplus-nano-blockchain-small",
        "package_path": TASK.relative_to(ROOT).as_posix(),
        "manifest_path": (TASK / "breadth-task.yaml").relative_to(ROOT).as_posix(),
        "source_path": source.relative_to(ROOT).as_posix(),
        "source_sha256": _sha256(source),
        "config_local_path": "upstream/specifications/NanoBlockchain/MCNanoSmall.cfg",
        "config_upstream_path": "specifications/NanoBlockchain/MCNanoSmall.cfg",
        "config_sha256": _sha256(config),
        "module_name": "MCNano",
        "variables": [
            "distributedLedger",
            "hashFunction",
            "lastHash",
            "received",
        ],
        "constants": sorted(
            module._root_constant_declarations(source.read_text(encoding="utf-8"))
        ),
    }
    aliases, _ = module.infer_audited_configured_spec_aliases(
        probe, include_configured_semantics=True
    )
    return {**probe, **aliases}


def test_generic_multiline_parameterized_body_is_recovered_with_formals() -> None:
    module = _probe_module()
    source = """---- MODULE Example ----
Helper(value) ==
    value + 1

Configured(item, oldValue, newValue) ==
    LET computed == Helper(item) IN
    /\\ newValue = computed
    /\\ oldValue <= newValue
====
"""

    environment = module._root_operator_expression_environment(source)

    assert environment["Helper"] == (["value"], "value + 1")
    assert environment["Configured"] == (
        ["item", "oldValue", "newValue"],
        "LET computed == Helper(item) IN /\\ newValue = computed "
        "/\\ oldValue <= newValue",
    )


def test_generic_dependency_tokens_distinguish_modules_and_members() -> None:
    module = _probe_module()
    expression = "INSTANCE Dependency"
    qualified = "Local!Value = record.field"

    assert module._instance_module_identifiers(expression) == {"Dependency"}
    assert module._qualified_member_identifiers(qualified) == {"Value", "field"}


def test_nano_binding_copies_exact_multiline_dependency_closure() -> None:
    module = _probe_module()
    probe = _nano_probe(module)

    bindings, evidence = module.infer_audited_config_bindings(probe)

    assert bindings["parameterized_constant_arities"] == {"CalculateHash": 3}
    assert list(bindings["config_scope_operators"]) == [
        "KeyPair",
        "Ownership",
        "N",
        "HashOf",
        "CalculateHashImpl",
    ]
    assert bindings["config_scope_operator_parameters"] == {
        "CalculateHashImpl": ["block", "oldLastHash", "newLastHash"],
        "HashOf": ["block"],
    }
    assignment = next(
        item
        for item in evidence["assignments"]
        if item.get("name") == "CalculateHash"
    )
    assert assignment["single_line"] is False
    assert assignment["multiline_body_recovered"] is True

    contract = ObservableSemanticContract.model_validate(
        module.semantic_contract({**probe, **bindings})
    )
    frozen = ObservableSemanticContract.model_validate(
        yaml.safe_load((TASK / "semantic-contract.yaml").read_text(encoding="utf-8"))
    )
    assert contract == frozen


def test_nano_frozen_identity_passes_both_behavioral_directions() -> None:
    report = json.loads(
        (TASK / "exact-source-identity.json").read_text(encoding="utf-8")
    )
    task = report["tasks"][0]

    assert task["semantic_equivalence_assessed"] is True
    assert task["semantic_pass"] is True
    assert task["official_pass"] is None
    assert task["source_sha256"] == _sha256(
        TASK / "upstream/specifications/NanoBlockchain/MCNano.tla"
    )
    assert task["config_sha256"] == _sha256(
        TASK / "upstream/specifications/NanoBlockchain/MCNanoSmall.cfg"
    )
    for direction in task["directions"].values():
        assert direction["verdict"] == "pass"
        assert direction["distinct_states"] == 3003
        assert direction["depth"] == 7
