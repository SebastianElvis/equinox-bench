from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
from collections import Counter
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/task-local-trace-promotion-batch-v1.json"
SAFE = {
    "asyncio-lock-cancel-holder-bug",
    "btree-key-value-store-core",
    "kame-chunk-recycle-microscopic",
    "kame-orphan-chain-adoption",
    "kayadb-wal-crash-recovery",
    "reusable-thread-barrier-core",
}


def load_promoter():
    path = ROOT / "scripts/promote_frozen_trace_basis_batch.py"
    spec = importlib.util.spec_from_file_location("frozen_trace_promoter_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_largest_safe_batch_and_exclusions_are_frozen() -> None:
    report = load_json(REPORT)
    assert report["diagnostic_only"] is True
    assert report["official_pass"] is None
    assert report["summary"] == {
        "eligible_count": 6,
        "excluded_count": 19,
        "exclusion_reason_counts": {
            "already_promoted": 2,
            "generic_next_labels": 4,
            "missing_required_action_labels": 6,
            "required_action_mismatch": 6,
            "stale_provenance": 1,
        },
        "frozen_basis_count": 25,
        "task_output_count": 18,
    }
    assert {item["task_id"] for item in report["eligible_tasks"]} == SAFE
    assert len({item["task_id"] for item in report["excluded_tasks"]}) == 19
    assert report["generation"]["no_new_execution"] is True
    assert report["generation"]["changes_protocol_semantics"] is False
    assert report["generation"]["changes_finite_scope"] is False
    assert report["claims"] == {"calibration_acceptance": None, "official_pass": None}


def test_promoted_outputs_are_deterministic() -> None:
    promoter = load_promoter()
    outputs, report = promoter.build()
    assert REPORT.read_bytes() == report
    assert len(outputs) == 18
    assert all(path.read_bytes() == content for path, content in outputs.items())


@pytest.mark.parametrize("task_id", sorted(SAFE))
def test_task_local_positive_graph_is_exact_frozen_graph(task_id: str) -> None:
    frozen_path = ROOT / f"trace-bases/{task_id}-small-v1.json"
    local_path = ROOT / f"breadth-tasks/{task_id}/projected-trace-basis.json"
    frozen, local = load_json(frozen_path), load_json(local_path)
    assert local["diagnostic_only"] is True
    assert local["official_pass"] is None
    assert local["claims"]["official_benchmark_pass"] is None
    assert local["projected_graph"] == frozen["projected_graph"]
    assert local["projection"] == frozen["projection"]
    assert local["exhaustion"] == frozen["exhaustion"]
    assert len(local["projected_graph"]["states"]) == local["exhaustion"]["distinct_raw_states"]
    reference = local["provenance"]["frozen_trace_basis"]
    assert reference["path"] == f"trace-bases/{task_id}-small-v1.json"
    assert reference["sha256"] == hashlib.sha256(frozen_path.read_bytes()).hexdigest()
    committed = subprocess.run(
        ["git", "show", f"HEAD:{reference['path']}"], cwd=ROOT, check=True, capture_output=True,
    ).stdout
    assert committed == frozen_path.read_bytes()
    assert local["provenance"]["task_local_promotion"]["no_new_execution"] is True


@pytest.mark.parametrize("task_id", sorted(SAFE))
def test_positive_and_negative_traces_cover_and_distinguish_all_actions(task_id: str) -> None:
    package = ROOT / "breadth-tasks" / task_id
    positive = load_json(package / "projected-trace-basis.json")
    negative = load_json(package / "negative-trace-basis.json")
    graph = positive["projected_graph"]
    states = {item["state_id"]: item["values"] for item in graph["states"]}
    initials = set(graph["initial_state_ids"])
    edges = {(item["from_state_id"], item["action"], item["to_state_id"])
             for item in graph["edges"]}
    actions = set(graph["actions"])
    assert len(positive["positive_traces"]) == 20
    assert positive["positive_trace_coverage"]["all_projected_actions_covered"] is True
    assert set(positive["positive_trace_coverage"]["actions"]) == actions
    for trace in positive["positive_traces"]:
        previous = trace["initial_state_id"]
        assert previous in initials
        for step in trace["steps"]:
            assert step["from_state_id"] == previous
            assert (previous, step["action"], step["to_state_id"]) in edges
            assert step["post"] == states[step["to_state_id"]]
            previous = step["to_state_id"]
    assert negative["diagnostic_only"] is True
    assert negative["official_pass"] is None
    assert len(negative["negative_traces"]) == 20
    assert negative["coverage"]["all_projected_actions_distinguished"] is True
    assert set(negative["coverage"]["actions"]) == actions
    for trace in negative["negative_traces"]:
        rejected = trace["expected_rejection"]["step_index"]
        previous = trace["initial_state_id"]
        for index, step in enumerate(trace["steps"]):
            assert step["from_state_id"] == previous
            assert ((previous, step["action"], step["to_state_id"]) in edges) == (index < rejected)
            assert step["post"] == states[step["to_state_id"]]
            previous = step["to_state_id"]


@pytest.mark.parametrize("task_id", sorted(SAFE))
def test_action_reachability_is_bound_to_source_and_exact_edges(task_id: str) -> None:
    package = ROOT / "breadth-tasks" / task_id
    action = load_json(package / "action-reachability.json")
    positive = load_json(package / "projected-trace-basis.json")
    counts = Counter(item["action"] for item in positive["projected_graph"]["edges"])
    assert action["diagnostic_only"] is True
    assert action["official_pass"] is None
    assert action["generation"] == {
        "changes_finite_scope": False,
        "changes_protocol_semantics": False,
        "mode": "mechanical_frozen_graph_promotion_v1",
        "no_new_execution": True,
    }
    assert action["coverage"]["every_required_action_reachable"] is True
    assert action["coverage"]["every_reachable_action_has_positive_trace"] is True
    assert action["coverage"]["unreachable_actions"] == []
    assert {item["name"] for item in action["source_actions"]} == set(counts)
    for item in action["source_actions"]:
        source = ROOT / item["path"]
        assert hashlib.sha256(source.read_bytes()).hexdigest() == item["sha256"]
        assert item["projected_edge_count"] == counts[item["name"]] > 0
        assert item["positive_trace_ids"]
        assert item["reachable_in_exact_graph"] is True
        line = source.read_text(encoding="utf-8").splitlines()[item["line"] - 1]
        assert item["name"] in line
    assert action["claims"] == {"calibration_acceptance": None, "official_pass": None}


def test_promotion_rejects_invalid_action_signatures_and_stale_sections(
    tmp_path: Path,
) -> None:
    promoter = load_promoter()
    with pytest.raises(promoter.Ineligible, match="invalid action signature"):
        promoter.action_name("Bad(x")
    prompt = tmp_path / "prompt.md"
    prompt.write_text("## Observable Interface\n\n- Actions: `A`\n", encoding="utf-8")
    item = {"role": "observable_interface_section", "path": str(prompt), "sha256": "0" * 64}
    with pytest.raises(promoter.Ineligible, match="section hash differs"):
        promoter.validate_interface_evidence([item])
