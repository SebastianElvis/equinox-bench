from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/projected-trace-cap5000-batch4-v1.json"
SCRIPT = ROOT / "scripts/run_projected_trace_batch_4.py"
SELECTED = [
    "btree-key-value-store-core",
    "kame-chunk-recycle-microscopic",
    "spanning-tree-all-topologies",
]


def load_report() -> dict[str, object]:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_batch_4_registry_is_deterministic_and_valid() -> None:
    subprocess.run(
        ["uv", "run", "python", str(SCRIPT), "--output", str(REPORT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_batch_4_selection_and_capacity_are_frozen() -> None:
    report = load_report()
    assert report["selected_task_ids"] == SELECTED
    assert report["summary"] == {
        "audited_tasks": 37,
        "eligible_tasks": 37,
        "selected_tasks": 3,
        "by_result": {"extracted": 3},
    }
    assert report["policy"]["selection_limit"] == 5
    assert report["policy"]["capacity_change"] == {
        "previous_max_raw_states": 2_500,
        "new_max_raw_states": 5_000,
        "semantic_change": False,
    }
    over_cap = [
        item
        for item in report["ranking"]
        if item["disposition"] == "not_selected_over_state_cap"
    ]
    assert (over_cap[0]["task_id"], over_cap[0]["distinct_states"]) == (
        "azure-engine-reclamation-recovery",
        11_425,
    )


def test_batch_4_evidence_is_complete_unpadded_and_hash_bound() -> None:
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


def test_batch_4_cumulative_counts_are_exact() -> None:
    cumulative = load_report()["cumulative_audit"]
    assert cumulative["counts"] == {
        "eligible_tasks": 37,
        "prior_trace_bases": 21,
        "new_trace_bases": 3,
        "failed_closed_this_batch": 0,
        "trace_bases_after_batch": 24,
        "eligible_without_trace_basis": 13,
    }
    assert cumulative["new_trace_basis_task_ids"] == SELECTED
    assert len(cumulative["trace_basis_task_ids_after_batch"]) == 24
    assert len(set(cumulative["trace_basis_task_ids_after_batch"])) == 24
