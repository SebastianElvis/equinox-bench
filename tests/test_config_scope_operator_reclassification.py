from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from tla_agent_bench.breadth_semantic import ObservableSemanticContract


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
AUDIT = ROOT / "registry/upstream-smaller-config-audit-v2.json"


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_pingcap_scope_operators_are_not_reclassified_as_model_values() -> None:
    module = probe_module()
    probes = module.frozen_probe_inputs(AUDIT, ["pingcap-distributed-transaction"])
    bindings, evidence = module.infer_audited_config_bindings(probes[0])
    expected = {
        "CLIENT_PRIMARY": "ClientPrimary",
        "CLIENT_READ_KEY": "ClientReadKeys",
        "CLIENT_WRITE_KEY": "ClientWriteKeys",
        "KEY": "Keys",
        "OPTIMISTIC_CLIENT": "OptimistiicClient",
        "PESSIMISTIC_CLIENT": "PessimisticClient",
    }
    assert bindings["config_scope_substitutions"] == expected
    assert bindings["config_model_value_substitutions"] == {}
    assert set(bindings["config_scope_operators"]) == set(expected.values())
    assert all(
        entry["kind"] == "root_constant_config_scope_operator"
        for entry in evidence["assignments"][:6]
    )
    ObservableSemanticContract.model_validate(
        module.semantic_contract({**probes[0], **bindings})
    )


def test_v2_audit_still_pins_the_exact_test3_bytes() -> None:
    report = json.loads(AUDIT.read_text(encoding="utf-8"))
    proof = next(
        item
        for item in report["proofs"]
        if item["task_id"] == "pingcap-distributed-transaction"
    )
    scope = next(
        item for item in proof["scope_modules"] if item["role"] == "smaller"
    )
    assert scope["sha256"] == "0bd7c3ef73e864377b14939e2951cbffd6bff34b03ceaa7abea97b1e33687942"
