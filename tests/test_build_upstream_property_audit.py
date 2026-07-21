from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_upstream_property_audit.py"


def load_module():
    spec = importlib.util.spec_from_file_location("upstream_property_audit", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_parse_inline_and_multiline_property_directives() -> None:
    module = load_module()
    result = module.parse_config_properties(
        r"""
        SPECIFICATION Spec
        INVARIANTS TypeOK Agreement
        PROPERTY
          Termination
          Delivery \* explanation
        CHECK_DEADLOCK FALSE
        """
    )

    assert result == {
        "configured": [
            {"kind": "invariant", "name": "TypeOK"},
            {"kind": "invariant", "name": "Agreement"},
            {"kind": "property", "name": "Termination"},
            {"kind": "property", "name": "Delivery"},
        ],
        "parse_errors": [],
    }


@pytest.mark.parametrize(
    "name, expected",
    [
        ("TypeOK", True),
        ("TypeInvariant", True),
        ("PCTypeOK", True),
        ("TPTypeOK", True),
        ("TypeOKHS", True),
        ("LM_Inner_TypeInvariant", True),
        ("TypingInvariant", True),
        ("Agreement", False),
        ("MemorySafety", False),
    ],
)
def test_type_only_name_classification(name: str, expected: bool) -> None:
    assert load_module().is_type_only(name) is expected


def test_parser_fails_closed_on_non_identifier_property_token() -> None:
    result = load_module().parse_config_properties("INVARIANT TypeOK, Safety\n")

    assert result["configured"] == [
        {"kind": "invariant", "name": "Safety"}
    ]
    assert result["parse_errors"] == [
        "line 1: unsupported property token 'TypeOK,'"
    ]


def test_parser_ignores_nested_block_comments_after_property() -> None:
    result = load_module().parse_config_properties(
        """
        INVARIANT Coherence
        (* This prose is not another property.
           (* Nested comment. *)
        *)
        SPECIFICATION Spec
        """
    )

    assert result == {
        "configured": [{"kind": "invariant", "name": "Coherence"}],
        "parse_errors": [],
    }


def test_generated_audit_matches_scored_slate_and_independent_reviews() -> None:
    module = load_module()
    combined = yaml.safe_load(
        (ROOT / "registry" / "upstream-property-audit-v1.yaml").read_text()
    )
    assert combined == module.build(generated_at="2026-07-21")
    assert combined["summary"]["tasks_requiring_manual_or_replacement_review"] == 10

    combined_classes = {
        item["task_id"]: item["classification"] for item in combined["tasks"]
    }
    mappings = {
        "concurrent": {
            "configured_meaningful_property": "meaningful_property_configured",
            "missing_config": "missing_imported_config",
            "only_type_checking": "type_only_configured",
            "no_configured_property": "no_property_directive",
        },
        "distributed": {
            "configured_meaningful_invariant_or_property": (
                "meaningful_property_configured"
            ),
            "missing_config": "missing_imported_config",
            "only_type_checking": "type_only_configured",
            "no_configured_property": "no_property_directive",
            "unresolved_syntax": "unresolved_config_syntax",
        },
    }
    for domain, mapping in mappings.items():
        review = yaml.safe_load(
            (
                ROOT
                / "registry"
                / f"upstream-property-audit-{domain}-v1.yaml"
            ).read_text()
        )
        for item in review["tasks"]:
            if item["task_id"] in combined_classes:
                assert combined_classes[item["task_id"]] == mapping[
                    item["classification"]
                ]

    assert all(
        combined_classes[task_id] == "meaningful_property_configured"
        for task_id in {
            "cf1s-one-step-crash-consensus",
            "julia-scheduler-wakeup",
            "nbacg-failure-sensitive-atomic-commit",
            "sdp-zero-trust-access-protocol",
            "evolv-bft-byzantine-core",
            "wasp-asynchronous-verifiable-secret-sharing",
            "wasp-bracha-reliable-broadcast",
            "one-shot-primary-backup-replication",
            "fortress-rollback-input-queue",
            "tcp-connection-establishment",
            "mpmc-condition-variable-queue",
            "client-centric-two-phase-locking",
            "mvcc-transaction-termination",
            "saswap-succinct-atomic-swap",
            "minimalstdlib-lockfree-skiplist-reclamation",
            "alexander-dual-writes-vector-clock",
        }
    )
