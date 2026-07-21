from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/projected-trace-cap2500-batch3-v1.json"
SCRIPT = ROOT / "scripts/run_projected_trace_batch_3.py"
SELECTED = [
    "spanning-tree-topology",
    "bounded-blocking-queue",
    "kame-orphan-chain-adoption",
    "pingcap-distributed-transaction",
    "kame-separate-counts-orphan-chain",
]


def load_report() -> dict[str, object]:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_batch_3_registry_is_deterministic_and_valid() -> None:
    subprocess.run(
        ["uv", "run", "python", str(SCRIPT), "--output", str(REPORT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_batch_3_is_exactly_the_audited_retry_set() -> None:
    report = load_report()
    assert report["selected_task_ids"] == SELECTED
    assert report["policy"]["prior_state_limit_retry_task_ids"] == SELECTED
    assert report["policy"]["additional_selection_limit"] == 5
    assert report["policy"]["additional_tasks_selected"] == 0
    assert report["summary"] == {
        "audited_tasks": 35,
        "eligible_tasks": 35,
        "selected_tasks": 5,
        "by_result": {"extracted": 5},
    }


def test_state_cap_increase_is_capacity_only() -> None:
    report = load_report()
    assert report["policy"]["capacity_change"] == {
        "previous_max_raw_states": 1_000,
        "new_max_raw_states": 2_500,
        "semantic_change": False,
    }
    assert report["parameters"] == {
        "positive_trace_target": 20,
        "max_trace_depth": 12,
        "max_raw_states": 2_500,
        "timeout_seconds_per_task": 120,
        "seed": 20260721,
        "fingerprint_polynomial_index": 0,
        "workers": 1,
    }
    over_cap = [
        item
        for item in report["ranking"]
        if item["disposition"] == "not_selected_over_state_cap"
    ]
    assert (over_cap[0]["task_id"], over_cap[0]["distinct_states"]) == (
        "btree-key-value-store-core",
        2_641,
    )


def test_batch_3_evidence_is_complete_and_hash_bound() -> None:
    report = load_report()
    for result in report["results"]:
        assert result["status"] == "extracted"
        assert result["positive_traces"] == 20
        assert result["trace_shortfall"] == 0
        content = (ROOT / result["evidence_path"]).read_bytes()
        assert hashlib.sha256(content).hexdigest() == result["evidence_sha256"]
        payload = json.loads(content)
        assert payload["task_id"] == result["task_id"]
        assert payload["diagnostic_only"] is True
        assert payload["official_pass"] is None
        assert payload["exhaustion"]["states_left_on_queue"] == 0
        assert payload["exhaustion"]["distinct_raw_states"] == result[
            "distinct_raw_states"
        ]


def test_batch_3_cumulative_counts_are_exact() -> None:
    cumulative = load_report()["cumulative_audit"]
    assert cumulative["counts"] == {
        "eligible_tasks": 35,
        "prior_trace_bases": 16,
        "new_trace_bases": 5,
        "failed_closed_this_batch": 0,
        "trace_bases_after_batch": 21,
        "eligible_without_trace_basis": 14,
    }
    assert cumulative["new_trace_basis_task_ids"] == SELECTED
    assert len(cumulative["trace_basis_task_ids_after_batch"]) == 21
    assert len(set(cumulative["trace_basis_task_ids_after_batch"])) == 21
