from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import yaml

from tla_agent_bench.breadth_semantic import (
    ObservableSemanticContract,
    render_semantic_config,
)


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = (
    ROOT
    / "registry/declared-surface-write-through-cache-exact-config-v1.json"
)
ARMONIK_REPORT = (
    ROOT
    / "registry/declared-surface-armonik-task-processing-1-exact-config-v1.json"
)


def _probe_module():
    spec = importlib.util.spec_from_file_location("config_binding_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _exact_bindings(task_id: str):
    module = _probe_module()
    probes, _ = module.select_probes(
        count=1,
        include_task_ids={task_id},
        configured_spec_alias_preflight=True,
    )
    frozen_reports = {
        "write-through-cache-refinement": REPORT,
        "armonik-task-processing-1": ARMONIK_REPORT,
    }
    if not probes and task_id in frozen_reports:
        report = json.loads(
            frozen_reports[task_id].read_text(encoding="utf-8")
        )
        probes = [report["tasks"][0]]
    aliases, _ = module.infer_audited_configured_spec_aliases(
        probes[0], include_configured_semantics=True
    )
    probe = {**probes[0], **aliases}
    bindings, evidence = module.infer_audited_config_bindings(
        probe,
        configured_behavior_substitutions=probe.get(
            "configured_behavior_substitutions", {}
        ),
    )
    return module, probe, bindings, evidence


def test_multiline_finite_config_values_are_balanced_and_exact() -> None:
    module = _probe_module()
    parsed = module._constant_assignment_evidence(
        """CONSTANTS
Items = {
  first,
  second
}
"""
    )

    assert parsed == [
        {
            "name": "Items",
            "operator": "=",
            "value": "{ first, second }",
            "line": 2,
            "text": "Items = {",
        }
    ]


def test_governance_multiline_operator_override_uses_pinned_value() -> None:
    _, _, bindings, _ = _exact_bindings("dfinity-governance-ledger")

    assert bindings["nullary_operator_overrides"] == {
        "User_Account_Ids": "{ User_Account_Id_1 }"
    }


def test_ccf_parameterized_export_has_exact_source_environment() -> None:
    _, _, bindings, evidence = _exact_bindings("ccf-abstract-consensus")

    assert bindings["exported_operator_substitutions"] == {
        "Seq": "MCSeq",
        "TypeOK": "MCTypeOK",
    }
    assert bindings["config_scope_operator_parameters"] == {"MCSeq": ["S"]}
    assert bindings["config_scope_operators"]["MCTypeOK"] == (
        "cLogs \\in [MCServers -> BoundedSeq(MCTerms, 4 + MaxExtend)]"
    )
    assignments = evidence["assignments"]
    seq = next(item for item in assignments if item.get("name") == "Seq")
    assert seq["target_path"].endswith("/MCabs.tla")
    assert seq["arity"] == 1


def test_armonik_standard_finite_set_export_has_exact_extends_evidence() -> None:
    _, _, bindings, evidence = _exact_bindings("armonik-task-processing-1")

    assert bindings["exported_operator_substitutions"] == {
        "IsDenumerableSet": "IsFiniteSet"
    }
    assignment = next(
        item
        for item in evidence["assignments"]
        if item.get("name") == "IsDenumerableSet"
    )
    assert assignment["kind"] == "exported_standard_operator_substitution"
    assert assignment["arity"] == 1
    assert assignment["target_resolution"] == {
        "kind": "pinned_standard_extends_export",
        "module": "FiniteSets",
        "operator": "IsFiniteSet",
        "public_extends_closure": True,
    }
    assert bindings["config_scope_extends"] == ["FiniteSets"]
    assert bindings["config_scope_exported_operators"] == ["IsFiniteSet"]


def test_cache_bounded_choose_and_first_constant_header_are_preserved() -> None:
    module, probe, bindings, _ = _exact_bindings(
        "write-through-cache-refinement"
    )
    assert bindings["config_scope_operators"]["MCInitMemInt"] == (
        "{<<CHOOSE p \\in Proc : TRUE, SemanticOverride_NoVal>>}"
    )

    contract = ObservableSemanticContract.model_validate(
        module.semantic_contract({**probe, **bindings})
    )
    finite_config = module.constants_only(
        (ROOT / probe["package_path"] / probe["config_local_path"]).read_text(
            encoding="utf-8"
        )
    )
    rendered = render_semantic_config(
        finite_config,
        nullary_operator_overrides=contract.nullary_operator_overrides,
        module_scoped_operator_overrides=(
            contract.module_scoped_operator_overrides
        ),
        config_model_values=contract.config_model_values,
        declared_constants=contract.constants,
        parameterized_constant_arities=contract.parameterized_constant_arities,
        instantiated_modules=[contract.oracle_module, contract.candidate_module],
        exported_operator_substitutions=(
            contract.exported_operator_substitutions
        ),
        exported_constant_substitutions=(
            contract.exported_constant_substitutions
        ),
        config_model_value_substitutions=(
            contract.config_model_value_substitutions
        ),
        config_scope_substitutions=contract.config_scope_substitutions,
        configured_behavior_substitutions=(
            contract.configured_behavior_substitutions
        ),
    )

    assert rendered.lstrip().startswith("CONSTANTS")
    assert "Proc = {p1, p2}" in rendered


def test_cache_exact_identity_report_passes_both_directions() -> None:
    module = _probe_module()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)

    task = report["tasks"][0]
    assert task["task_id"] == "write-through-cache-refinement"
    assert task["classification"] == "pass"
    assert task["semantic_equivalence_assessed"] is True
    assert task["semantic_pass"] is True
    for direction in task["directions"].values():
        assert direction["verdict"] == "pass"
        assert direction["states_generated"] == 33366
        assert direction["distinct_states"] == 5196
        assert direction["depth"] == 18

    contract = ObservableSemanticContract.model_validate(
        yaml.safe_load(
            (
                ROOT
                / "breadth-tasks/write-through-cache-refinement/semantic-contract.yaml"
            ).read_text(encoding="utf-8")
        )
    )
    assert contract.oracle_init_operator_path == ["Init"]
    assert contract.oracle_next_operator_path == ["Next"]
