from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/projected-trace-smallest10-batch2-v1.json"
SCRIPT = ROOT / "scripts/run_projected_trace_batch_2.py"
SELECTED = [
    "synchronous-termination-apalache-instance",
    "chang-roberts-apalache-instance",
    "chang-roberts-ring-election-checker",
    "kame-atomic-shared-orphan-chain",
    "asyncio-lock-cancel-holder-bug",
    "spanning-tree-topology",
    "bounded-blocking-queue",
    "kame-orphan-chain-adoption",
    "pingcap-distributed-transaction",
    "kame-separate-counts-orphan-chain",
]
EXTRACTED = SELECTED[:5]
FAILED_CLOSED = SELECTED[5:]


def load_report() -> dict[str, object]:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_batch_2_registry_is_deterministic_and_valid() -> None:
    subprocess.run(
        ["uv", "run", "python", str(SCRIPT), "--output", str(REPORT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_batch_2_selection_and_outcomes_are_frozen() -> None:
    report = load_report()
    assert report["selected_task_ids"] == SELECTED
    assert report["summary"] == {
        "audited_tasks": 35,
        "eligible_tasks": 35,
        "selected_tasks": 10,
        "by_result": {"extracted": 5, "failed_closed": 5},
    }
    results = {item["task_id"]: item for item in report["results"]}
    for task_id in EXTRACTED:
        assert results[task_id]["status"] == "extracted"
        assert results[task_id]["positive_traces"] == 20
        assert results[task_id]["trace_shortfall"] == 0
    for task_id in FAILED_CLOSED:
        assert results[task_id] == {
            "task_id": task_id,
            "status": "failed_closed",
            "reason_code": "state_limit_exceeded",
            "evidence_path": None,
            "official_pass": None,
        }


def test_batch_2_evidence_hashes_and_complete_graphs() -> None:
    report = load_report()
    for result in report["results"]:
        if result["status"] != "extracted":
            continue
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


def test_cumulative_audit_is_exact() -> None:
    cumulative = load_report()["cumulative_audit"]
    assert cumulative["counts"] == {
        "eligible_tasks": 35,
        "prior_trace_bases": 11,
        "new_trace_bases": 5,
        "failed_closed_this_batch": 5,
        "trace_bases_after_batch": 16,
        "eligible_without_trace_basis": 19,
    }
    assert cumulative["new_trace_basis_task_ids"] == EXTRACTED
    assert cumulative["failed_closed_task_ids_this_batch"] == FAILED_CLOSED
    assert len(cumulative["trace_basis_task_ids_after_batch"]) == 16
    assert len(set(cumulative["trace_basis_task_ids_after_batch"])) == 16
