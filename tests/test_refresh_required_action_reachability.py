from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "refresh_required_action_reachability",
    ROOT / "scripts/refresh_required_action_reachability.py",
)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def _payload() -> dict:
    return {
        "kind": "upstream_artifact_smoke_diagnostic",
        "diagnostic_only": True,
        "official_pass": None,
        "semantic_score": None,
        "diagnostic_passed": True,
        "gates": {
            "package": True,
            "sany": True,
            "original_tlc": True,
            "required_api": True,
            "required_action_reachability": None,
        },
        "tlc": [
            {
                "passed": True,
                "action_counts": {"Send": 8, "Receive": 0},
            }
        ],
    }


def test_refresh_payload_records_missing_required_action() -> None:
    result = MODULE.refresh_payload(
        _payload(),
        {
            "available": True,
            "passed": True,
            "required_actions": ["Receive", "Send"],
        },
    )

    assert result["gates"]["required_action_reachability"] is False
    assert result["required_action_reachability"]["missing_actions"] == [
        "Receive"
    ]
    assert result["diagnostic_passed"] is False
    assert result["official_pass"] is None
    assert result["semantic_score"] is None


def test_refresh_payload_does_not_mutate_input() -> None:
    payload = _payload()
    MODULE.refresh_payload(
        payload,
        {
            "available": True,
            "passed": True,
            "required_actions": ["Send"],
        },
    )

    assert payload["gates"]["required_action_reachability"] is None
