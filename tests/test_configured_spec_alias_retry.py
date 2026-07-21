from __future__ import annotations

import importlib.util
from pathlib import Path

import yaml

from tla_agent_bench.breadth_semantic import (
    ObservableSemanticContract,
    render_refinement_wrapper,
)


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"


def _module():
    spec = importlib.util.spec_from_file_location("configured_spec_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _probe(task_id: str) -> dict[str, object]:
    audit = yaml.safe_load(
        (ROOT / "registry/contract-scaffolding-audit.yaml").read_text()
    )
    record = next(item for item in audit["tasks"] if item["task_id"] == task_id)
    manifest_path = ROOT / record["manifest_path"]
    manifest = yaml.safe_load(manifest_path.read_text())
    config = next(
        item for item in manifest["local_files"] if item.get("role") == "config"
    )
    return {
        "task_id": task_id,
        "manifest_path": record["manifest_path"],
        "package_path": manifest_path.parent.relative_to(ROOT).as_posix(),
        "source_path": record["root"]["local_path"],
        "source_sha256": record["root"]["sha256"],
        "module_name": record["root"]["module_name"],
        "constants": record["declared_surface"]["constants"],
        "variables": record["declared_surface"]["variables"],
        "config_local_path": config["local_path"],
        "config_sha256": config["sha256"],
    }


def test_audits_configured_spec_alias_families_from_pinned_sources() -> None:
    module = _module()
    expected = {
        "ccf-multi-node-consistency": (
            ["Init"],
            ["MCNextMultiNodeAction"],
        ),
        "aiorwlock-current-production": (["LockInit"], ["Next"]),
        "voucher-transaction-lifecycle": (["VInit"], ["VNext"]),
        "asyncio-lock-canceled-waiter-bug": (["s1", "Init"], ["Next"]),
        "asyncio-lock-canceled-waiter-fix": (["s1", "Init"], ["Next"]),
    }
    for task_id, (init_path, next_path) in expected.items():
        aliases, evidence = module.infer_audited_configured_spec_aliases(
            _probe(task_id)
        )
        assert aliases == {
            "oracle_init_operator_path": init_path,
            "oracle_next_operator_path": next_path,
        }
        assert evidence["mode"] == module.CONFIGURED_SPEC_ALIAS_MODE
        assert evidence["root"]["source_sha256"] == _probe(task_id)[
            "source_sha256"
        ]
        assert evidence["config"]["sha256"] == _probe(task_id)["config_sha256"]
        assert evidence["operators"]["init"]["path"] == init_path
        assert evidence["operators"]["next"]["path"] == next_path
        for operator in evidence["operators"].values():
            assert operator["source_line"] > 0
            assert len(operator["source_sha256"]) == 64


def test_qualified_instance_resolution_is_exact_and_unsubstituted() -> None:
    module = _module()
    _, evidence = module.infer_audited_configured_spec_aliases(
        _probe("asyncio-lock-canceled-waiter-bug")
    )
    init = evidence["operators"]["init"]
    assert init["resolution"] == "plain_named_instance"
    assert init["instance"]["alias"] == "s1"
    assert init["instance"]["module"] == "step1"
    assert init["instance"]["source_text"] == "s1 == INSTANCE step1"
    assert init["instance"]["no_substitutions"] is True
    assert init["module"] == "step1"
    assert init["source_text"].startswith("Init ==")


def test_wrapper_uses_oracle_path_but_preserves_candidate_api() -> None:
    contract = ObservableSemanticContract(
        oracle_module="step2",
        variables=["x"],
        oracle_init_operator_path=["s1", "Init"],
        oracle_next_operator_path=["Next"],
    )
    oracle_to_candidate = render_refinement_wrapper(
        module_name="O2C",
        source_module="step2",
        target_module="Solution",
        contract=contract,
    )
    assert "/\\ Source!s1!Init" in oracle_to_candidate
    assert "semanticViolation = ~Target!Init" in oracle_to_candidate
    candidate_to_oracle = render_refinement_wrapper(
        module_name="C2O",
        source_module="Solution",
        target_module="step2",
        contract=contract,
    )
    assert "/\\ Source!Init" in candidate_to_oracle
    assert "semanticViolation = ~Target!s1!Init" in candidate_to_oracle


def test_configured_spec_parser_fails_closed_on_ambiguous_shapes() -> None:
    module = _module()
    for config in (
        "SPECIFICATION\n",
        "SPECIFICATION Spec\nSPECIFICATION Other\n",
        "SPECIFICATION Spec!Nested\n",
    ):
        try:
            module._configured_specification_evidence(config)
        except ValueError:
            pass
        else:
            raise AssertionError("unsafe configured SPECIFICATION was accepted")
    for body in (
        "Init /\\ []Next",
        "Init /\\ [][Next(x)]_vars",
        "Init \\/ Other /\\ [][Next]_vars",
        "a!b!Init /\\ [][Next]_vars",
    ):
        try:
            module._decompose_spec_body(body)
        except ValueError:
            pass
        else:
            raise AssertionError("unsafe specification decomposition was accepted")


def test_configured_spec_parser_accepts_toolbox_unindented_continuation() -> None:
    module = _module()
    evidence = module._configured_specification_evidence(
        "\\* SPECIFICATION definition\nSPECIFICATION\nRTSpec\n"
    )
    assert evidence == {
        "name": "RTSpec",
        "line": 2,
        "text": "SPECIFICATION",
        "directive_line": 2,
        "name_line": 3,
        "name_text": "RTSpec",
    }


def test_configured_spec_parser_rejects_nonidentifier_continuation() -> None:
    module = _module()
    for continuation in ("Spec!Nested", "Spec Other", "123"):
        try:
            module._configured_specification_evidence(
                f"SPECIFICATION\n{continuation}\n"
            )
        except ValueError as error:
            assert "continuation must name one identifier" in str(error)
        else:
            raise AssertionError("unsafe configured continuation was accepted")


def test_configured_spec_and_sany_export_preflights_are_mutually_exclusive() -> None:
    module = _module()
    try:
        module.build_report(
            image="unused",
            timeout_seconds=1,
            audited_configured_spec_alias_retry=True,
            sany_operator_export_preflight=True,
            probe_count=1,
        )
    except ValueError as error:
        assert "mutually exclusive" in str(error)
    else:
        raise AssertionError("incompatible operator preflights were accepted")
