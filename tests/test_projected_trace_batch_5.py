from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/projected-trace-cap5000-batch5-v1.json"
SCRIPT = ROOT / "scripts/run_projected_trace_batch_5.py"
TASK_ID = "single-lane-bridge-coordination"


def load_report() -> dict[str, object]:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_batch_5_registry_is_deterministic_and_valid() -> None:
    subprocess.run(
        ["uv", "run", "python", str(SCRIPT), "--output", str(REPORT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_batch_5_selects_only_the_new_under_cap_task() -> None:
    report = load_report()
    assert report["selected_task_ids"] == [TASK_ID]
    assert report["summary"] == {
        "audited_tasks": 39,
        "eligible_tasks": 39,
        "selected_tasks": 1,
        "by_result": {"extracted": 1},
    }
    assert report["policy"]["selection_limit"] == 1
    assert report["policy"]["capacity_change"] == {
        "previous_max_raw_states": 5_000,
        "new_max_raw_states": 5_000,
        "semantic_change": False,
    }
    ranking = {item["task_id"]: item for item in report["ranking"]}
    assert ranking[TASK_ID]["distinct_states"] == 3_605
    assert ranking[TASK_ID]["disposition"] == "selected"
    assert ranking["phantom-read-copy-update-memory-safety"][
        "distinct_states"
    ] == 311_988
    assert ranking["phantom-read-copy-update-memory-safety"][
        "disposition"
    ] == "not_selected_over_state_cap"


def test_batch_5_evidence_is_complete_unpadded_and_hash_bound() -> None:
    result = load_report()["results"][0]
    assert result["task_id"] == TASK_ID
    assert result["status"] == "extracted"
    assert result["distinct_raw_states"] == 3_605
    assert result["projected_states"] == 3_605
    assert result["projected_edges"] == 13_128
    assert result["positive_traces"] == 20
    assert result["trace_shortfall"] == 0
    content = (ROOT / result["evidence_path"]).read_bytes()
    assert hashlib.sha256(content).hexdigest() == result["evidence_sha256"]
    payload = json.loads(content)
    assert payload["task_id"] == TASK_ID
    assert payload["diagnostic_only"] is True
    assert payload["official_pass"] is None
    assert payload["exhaustion"]["states_left_on_queue"] == 0
    assert payload["exhaustion"]["distinct_raw_states"] == 3_605


def test_batch_5_cumulative_and_next_rank_are_exact() -> None:
    report = load_report()
    cumulative = report["cumulative_audit"]
    assert cumulative["counts"] == {
        "eligible_tasks": 39,
        "prior_trace_bases": 24,
        "new_trace_bases": 1,
        "failed_closed_this_batch": 0,
        "trace_bases_after_batch": 25,
        "eligible_without_trace_basis": 14,
    }
    assert cumulative["new_trace_basis_task_ids"] == [TASK_ID]
    assert len(cumulative["trace_basis_task_ids_after_batch"]) == 25
    untraced = [
        item
        for item in report["ranking"]
        if item["eligible"]
        and item["disposition"]
        not in {"already_traced_before_batch", "selected"}
    ]
    assert (untraced[0]["task_id"], untraced[0]["distinct_states"]) == (
        "azure-engine-reclamation-recovery",
        11_425,
    )
