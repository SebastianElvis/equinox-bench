from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_contract_scaffolding_audit.py"
REGISTRY = ROOT / "registry" / "contract-scaffolding-audit.yaml"


def _builder_module():
    spec = importlib.util.spec_from_file_location(
        "build_contract_scaffolding_audit", SCRIPT
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _records() -> dict[str, dict]:
    data = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    return {record["task_id"]: record for record in data["tasks"]}


def test_contract_scaffolding_audit_is_exact_head_based_output() -> None:
    module = _builder_module()
    rendered = module.render_audit(module.build_audit())
    assert REGISTRY.read_text(encoding="utf-8") == rendered
    subprocess.run(
        ["uv", "run", "python", str(SCRIPT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_contract_scaffolding_audit_summary_and_non_claims() -> None:
    data = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    assert data["summary"] == {
        "tasks": 150,
        "parser_supported": 147,
        "parser_unsupported": 3,
        "semantic_contract_present": 74,
        "remaining_without_contract": 76,
        "high_confidence_without_contract": 40,
        "by_classification": {
            "high_confidence_declared_surface": 106,
            "partial_declared_surface_mentions": 12,
            "no_declared_surface_mentions": 12,
            "empty_top_level_surface": 17,
            "unsupported_parser_case": 3,
        },
    }
    assert len(data["tasks"]) == 150
    assert len({record["task_id"] for record in data["tasks"]}) == 150
    assert all(
        "not a semantic contract" in record["non_claim"]
        for record in data["tasks"]
    )


def test_known_vsr_surface_is_parsed_without_inference() -> None:
    record = _records()["vsr-revisited"]
    assert record["root"]["module_name"] == "VSR"
    assert record["declared_surface"]["constants"] == [
        "ClientCount",
        "CommitMsg",
        "DoViewChangeMsg",
        "GetStateMsg",
        "NewStateMsg",
        "Nil",
        "Normal",
        "PrepareMsg",
        "PrepareOkMsg",
        "Recovering",
        "RecoveryMsg",
        "RecoveryResponseMsg",
        "ReplicaCount",
        "ReplyMsg",
        "RequestMsg",
        "RestartEmptyLimit",
        "StartViewChangeMsg",
        "StartViewMsg",
        "StartViewOnTimerLimit",
        "Values",
        "ViewChange",
    ]
    assert record["declared_surface"]["variables"] == [
        "aux_client_acked",
        "aux_restart",
        "aux_svc",
        "clients",
        "messages",
        "rep_client_table",
        "rep_commit_number",
        "rep_dvc_recv",
        "rep_last_normal_view",
        "rep_log",
        "rep_op_number",
        "rep_peer_op_number",
        "rep_rec_number",
        "rep_rec_recv",
        "rep_sent_dvc",
        "rep_sent_sv",
        "rep_status",
        "rep_svc_recv",
        "rep_view_number",
        "replicas",
    ]
    assert record["classification"] == "high_confidence_declared_surface"


def test_known_azure_surfaces_are_complete_mentions() -> None:
    records = _records()
    bufferpool = records["azure-bufferpool-wake-before-release-wedge"]
    assert bufferpool["root"]["module_name"] == "BufferpoolSingleflight"
    assert bufferpool["declared_surface"] == {
        "constants": [
            "Keys",
            "MaxCancels",
            "NONE",
            "P",
            "PreserveOnCancel",
            "ReleaseBeforeWake",
            "StripePages",
            "Tasks",
        ],
        "variables": [
            "cancels",
            "freeCount",
            "holds",
            "ldr",
            "orphanPage",
            "parked",
            "slotPage",
            "ss",
            "st",
            "teePending",
            "tkey",
            "waitQ",
        ],
    }
    assert bufferpool["classification"] == "high_confidence_declared_surface"

    cow = records["azure-cow-btree-crash-consistency"]
    assert cow["root"]["module_name"] == "CowBtreeCrash"
    assert cow["declared_surface"] == {
        "constants": ["Data", "Key", "LBA", "MaxTxn", "MetaSlots", "NONE"],
        "variables": [
            "durable",
            "inflight",
            "loaded_root",
            "next_txn",
            "truth",
        ],
    }
    assert cow["classification"] == "high_confidence_declared_surface"


def test_qspinlock_surface_is_tracked_after_replacement() -> None:
    record = _records()["linux-qspinlock"]
    assert record["root"]["module_name"] == "qspinlock"
    assert record["declared_surface"]["constants"] == [
        "CPUS",
        "MAX_NODES",
        "PENDING_LOOPS",
        "defaultInitValue",
    ]
    assert record["semantic_contract_evidence"]["present"] is True
    assert record["classification"] == "partial_declared_surface_mentions"


def test_unsupported_cases_are_explicit_and_stable() -> None:
    unsupported = {
        record["task_id"]: record["parser"]["issues"]
        for record in _records().values()
        if not record["parser"]["supported"]
    }
    assert unsupported == {
        "byzantine-paxos-consistency-proof": [
            "unsupported_declaration_syntax"
        ],
        "kafka-kraft-kip-996": ["outer_module_terminator_not_found"],
        "two-phase-commit-btm": [
            "module_terminator_before_header",
            "outer_module_header_not_found",
        ],
    }


def test_multiline_declarations_and_parameterized_constants() -> None:
    module = _builder_module()
    parsed = module.parse_top_level_surface(
        b"""---- MODULE Demo ----
CONSTANTS A,
          Op(_, _),
          _Limit
VARIABLES x,
          y
====
"""
    )
    assert parsed == {
        "supported": True,
        "issues": [],
        "module_name": "Demo",
        "constants": ["A", "Op", "_Limit"],
        "variables": ["x", "y"],
    }
