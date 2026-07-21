from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/build_observable_interface_audit.py"
AUDIT = ROOT / "registry/observable-interface-generation-audit-v1.yaml"
SOURCE_GROUNDED_BATCH = {
    "bounded-blocking-queue",
    "chang-roberts-apalache-instance",
    "chang-roberts-ring-election-checker",
    "distributed-spanning-tree",
    "ewd426-self-stabilizing-token-ring",
    "practical-smr-multipaxos",
    "spanning-algorithm-checker",
    "spanning-tree-topology",
    "synchronous-termination-apalache-instance",
    "vsr-view-change-assume-new-view-change",
    "vsr-view-change-incremental-resend",
    "yoyo-election-with-pruning",
    "yoyo-election-without-pruning",
}


def load_module():
    spec = importlib.util.spec_from_file_location("interface_audit", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_observable_interface_audit_is_deterministic_and_complete() -> None:
    subprocess.run(
        [str(ROOT / ".venv/bin/python"), str(SCRIPT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    audit = yaml.safe_load(AUDIT.read_text(encoding="utf-8"))
    summary = audit["summary"]
    contract_count = len(
        list((ROOT / "breadth-tasks").glob("*/semantic-contract.yaml"))
    )
    assert summary["semantic_contract_tasks"] == contract_count
    assert sum(
        summary[key]
        for key in (
            "automatic_exact",
            "preexisting_interface_preserved",
            "unresolved",
        )
    ) == contract_count
    assert summary["automatic_exact"] == sum(
        item["classification"] == "automatic_exact" for item in audit["tasks"]
    )
    assert summary["preexisting_interface_preserved"] == sum(
        item["classification"] == "preexisting_interface_preserved"
        for item in audit["tasks"]
    )
    assert summary["unresolved"] == sum(
        item["classification"] == "unresolved" for item in audit["tasks"]
    )
    assert [item["task_id"] for item in audit["tasks"]] == sorted(
        item["task_id"] for item in audit["tasks"]
    )


def test_ambiguous_prompt_labels_fail_closed() -> None:
    module = load_module()
    section = "\n- Operators/actions: `Init`, `Next`, `Step(i)`\n"
    try:
        module.prompt_symbols(section)
    except ValueError as error:
        assert str(error) == "ambiguous_interface_label:operators/actions"
    else:
        raise AssertionError("ambiguous combined label was accepted")


def test_generated_records_pin_unique_source_name_and_arity() -> None:
    audit = yaml.safe_load(AUDIT.read_text(encoding="utf-8"))
    exact = [
        item for item in audit["tasks"] if item["classification"] == "automatic_exact"
    ]
    for record in exact:
        assert record["output_sha256"]
        assert record["module_closure"]
        assert "Init" in {value.split("(", 1)[0] for value in record["operators"]}
        assert "Next" in {value.split("(", 1)[0] for value in record["operators"]}


def test_generator_owned_interface_is_not_treated_as_preexisting() -> None:
    module = load_module()
    owned = yaml.safe_dump(
        {
            "schema_version": "0.2",
            "generation": "fail_closed_prompt_surface_v1",
        }
    ).encode("utf-8")
    legacy = yaml.safe_dump({"schema_version": "0.1"}).encode("utf-8")
    assert module.generator_owned_interface(owned)
    assert not module.generator_owned_interface(legacy)


def test_same_module_pluscal_redeclarations_are_the_only_tolerated_issue() -> None:
    module = load_module()
    assert module.interface_supported_surface(
        {"supported": False, "issues": ["duplicate_declaration"]}
    )
    assert not module.interface_supported_surface(
        {
            "supported": False,
            "issues": ["duplicate_declaration", "outer_module_terminator_not_found"],
        }
    )
    assert not module.interface_supported_surface(
        {"supported": False, "issues": ["constant_variable_name_overlap"]}
    )


def test_clarified_batch_signatures_are_unique_in_pinned_source() -> None:
    module = load_module()
    audit = yaml.safe_load(AUDIT.read_text(encoding="utf-8"))
    records = {item["task_id"]: item for item in audit["tasks"]}
    assert SOURCE_GROUNDED_BATCH <= records.keys()
    for task_id in sorted(SOURCE_GROUNDED_BATCH):
        record = records[task_id]
        assert record["classification"] == "automatic_exact"
        manifest_path = ROOT / "breadth-tasks" / task_id / "breadth-task.yaml"
        manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
        modules = module.module_inventory(
            manifest, str(manifest_path.relative_to(ROOT))
        )
        definitions = [
            definition
            for pinned_module in modules
            for definition in module.operator_definitions(
                module.head_blob(pinned_module["path"]), pinned_module
            )
        ]
        for signature in [*record["actions"], *record["operators"]]:
            required = module.signature_record(signature)
            matches = [
                definition
                for definition in definitions
                if definition["name"] == required["name"]
                and definition["arity"] == required["arity"]
            ]
            assert len(matches) == 1, (task_id, signature, matches)
