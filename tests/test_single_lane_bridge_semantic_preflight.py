from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/declared-surface-single-lane-bridge-string-set-v1.json"
TASK = ROOT / "breadth-tasks/single-lane-bridge-coordination"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_single_lane_bridge_exact_string_set_scope_is_promoted() -> None:
    assert _sha256(REPORT) == (
        "551a52f6dd2b9435f83aad0f87a8a05c4f9a55b262f642708c71dab12c39ecfb"
    )
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["summary"] == {"tasks": 1, "by_classification": {"pass": 1}}
    task = report["tasks"][0]
    assert task["task_id"] == "single-lane-bridge-coordination"
    assert task["semantic_pass"] is True
    assert task["variables"] == ["Location", "WaitingBeforeBridge"]
    assert task["exported_constant_substitutions"] == {
        "Bridge": "const_1615720459299213000",
        "CarsLeft": "const_1615720459299212000",
        "CarsRight": "const_1615720459299211000",
        "Positions": "const_1615720459299214000",
    }
    assert task["config_scope_operators"]["const_1615720459299211000"] == (
        '{"r1","r2"}'
    )
    assert task["config_scope_operators"]["const_1615720459299212000"] == (
        '{"l1","l2"}'
    )
    for direction in task["directions"].values():
        assert direction["verdict"] == "pass"
        assert direction["states_generated"] == 23_786
        assert direction["distinct_states"] == 3_605
        assert direction["depth"] == 29

    contract = yaml.safe_load((TASK / "semantic-contract.yaml").read_text())
    assert contract["config_scope_extends"] == ["FiniteSets", "Sequences"]
    assert contract["variables"] == task["variables"]
    assert _sha256(TASK / "semantic-contract.yaml") == (
        "d73ca62717538e985a2a7377399f66aca5594d6ee1e216e9db31bfc40b46efb3"
    )
    assert _sha256(TASK / "semantic-small.cfg") == (
        "2efb24f5711f0a5f48d7df86bc0c630d2c731a3ca972a22ae8e7a798c68e7086"
    )
