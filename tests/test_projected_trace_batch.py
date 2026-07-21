from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/projected-trace-smallest10-v1.json"
SCRIPT = ROOT / "scripts/run_projected_trace_batch.py"
SELECTED = [
    "byzantine-paxos-consensus",
    "spanning-algorithm-checker",
    "kame-chunk-claim-publication",
    "distributed-spanning-tree",
    "kayadb-wal-crash-recovery",
    "yoyo-election-without-pruning",
    "reusable-thread-barrier-core",
    "dining-philosophers",
    "yoyo-election-with-pruning",
    "synchronous-termination-abstraction",
]


def test_batch_registry_is_deterministic_and_valid() -> None:
    subprocess.run(
        [
            "uv",
            "run",
            "python",
            str(SCRIPT),
            "--output",
            str(REPORT),
            "--check",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def test_batch_selection_and_summary_are_frozen() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["selected_task_ids"] == SELECTED
    assert report["summary"] == {
        "audited_tasks": 35,
        "eligible_tasks": 35,
        "selected_tasks": 10,
        "by_result": {"extracted": 10},
    }
    assert report["diagnostic_only"] is True
    assert report["official_pass"] is None
    assert report["policy"]["base_already_traced"] == [
        "auxiliary-variable-lock"
    ]
    eligible = [item for item in report["ranking"] if item["eligible"]]
    assert [(item["distinct_states"], item["task_id"]) for item in eligible] == sorted(
        (item["distinct_states"], item["task_id"]) for item in eligible
    )


def test_every_extracted_basis_matches_the_registry_and_remains_diagnostic() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    for result in report["results"]:
        assert result["status"] == "extracted"
        assert result["official_pass"] is None
        path = ROOT / result["evidence_path"]
        content = path.read_bytes()
        assert hashlib.sha256(content).hexdigest() == result["evidence_sha256"]
        payload = json.loads(content)
        assert payload["task_id"] == result["task_id"]
        assert payload["official_pass"] is None
        assert payload["diagnostic_only"] is True
        assert len(payload["positive_traces"]) == result["positive_traces"]
        assert payload["trace_shortfall"] == result["trace_shortfall"]
        assert payload["exhaustion"]["states_left_on_queue"] == 0
        assert payload["exhaustion"]["distinct_raw_states"] == result[
            "distinct_raw_states"
        ]


def test_trace_target_is_met_exactly_when_the_exhausted_graph_permits() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    results = {item["task_id"]: item for item in report["results"]}
    for task_id in SELECTED[1:]:
        assert results[task_id]["positive_traces"] == 20
        assert results[task_id]["trace_shortfall"] == 0

    byzantine = results["byzantine-paxos-consensus"]
    assert byzantine["positive_traces"] == 3
    assert byzantine["trace_shortfall"] == 17
    payload = json.loads((ROOT / byzantine["evidence_path"]).read_text())
    graph = payload["projected_graph"]
    assert len(graph["initial_state_ids"]) == 1
    assert len(graph["edges"]) == 3
    targets = {edge["to_state_id"] for edge in graph["edges"]}
    assert not any(edge["from_state_id"] in targets for edge in graph["edges"])
