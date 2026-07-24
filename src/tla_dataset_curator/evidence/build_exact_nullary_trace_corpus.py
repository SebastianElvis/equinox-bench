#!/usr/bin/env python3
"""Build replay traces for an exact graph whose required actions are nullary."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.traces import TraceCorpus  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path}")
    return value


def load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected YAML mapping: {path}")
    return value


def paths(task_id: str) -> dict[str, Path]:
    package = ROOT / "dataset" / "tasks" / task_id
    return {
        "package": package,
        "positive": package / "projected-trace-basis.json",
        "negative": package / "negative-trace-basis.json",
        "action": package / "action-reachability.json",
        "contract": package / "analysis/semantic-validation/contract.yaml",
        "audit": package / "trace-replay-audit.json",
        "output": package / "trace-corpus.yaml",
    }


def graph_parts(task_id: str) -> tuple[dict[str, Any], dict[str, Any], dict[str, dict[str, str]], set[tuple[str, str, str]]]:
    task_paths = paths(task_id)
    positive, negative = load_json(task_paths["positive"]), load_json(task_paths["negative"])
    action, contract = load_json(task_paths["action"]), load_yaml(task_paths["contract"])
    if any(value.get("task_id") != task_id for value in (positive, negative, action)):
        raise ValueError("trace/action task identity differs")
    if any(value.get("diagnostic_only") is not True or value.get("official_pass", "missing") is not None
           for value in (positive, negative, action)):
        raise ValueError("trace/action evidence is not diagnostic-only")
    if negative.get("provenance", {}).get("positive_trace_basis", {}).get("sha256") != sha256(task_paths["positive"]):
        raise ValueError("negative basis is not bound to positive basis")
    source_actions = action.get("source_actions")
    if not isinstance(source_actions, list) or not source_actions:
        raise ValueError("source action evidence is absent")
    if any(item.get("arity") != 0 for item in source_actions):
        raise ValueError("generic nullary replay does not accept parameterized actions")
    graph = positive.get("projected_graph", {})
    raw_states, raw_edges = graph.get("states"), graph.get("edges")
    if (
        not isinstance(raw_states, list) or not isinstance(raw_edges, list)
        or positive.get("projection", {}).get("variables") != contract.get("variables")
        or len(raw_states) != positive.get("exhaustion", {}).get("distinct_raw_states")
        or positive.get("exhaustion", {}).get("states_left_on_queue") != 0
        or {item.get("name") for item in source_actions} != set(graph.get("actions", []))
        or action.get("coverage", {}).get("every_required_action_reachable") is not True
    ):
        raise ValueError("exact full-state nullary action graph is incomplete")
    states = {item["state_id"]: item["values"] for item in raw_states}
    edges = {(item["from_state_id"], item["action"], item["to_state_id"]) for item in raw_edges}
    if len(states) != len(raw_states) or len(edges) != len(raw_edges):
        raise ValueError("projected graph contains duplicate identities")
    return positive, negative, states, edges


def render_witness(
    raw: dict[str, Any], *, kind: str, states: dict[str, dict[str, str]],
    edges: set[tuple[str, str, str]], audit_records: dict[str, Any] | None,
) -> dict[str, Any]:
    trace_id, steps, initial = raw.get("trace_id"), raw.get("steps"), raw.get("initial_state_id")
    if not isinstance(trace_id, str) or not isinstance(steps, list) or not steps:
        raise ValueError("trace lacks an id or steps")
    if initial not in states or steps[0].get("from_state_id") != initial:
        raise ValueError(f"{trace_id}: initial state differs")
    previous = initial
    rendered = []
    rejection = raw.get("expected_rejection", {})
    for index, step in enumerate(steps):
        source, action, target = step.get("from_state_id"), step.get("action"), step.get("to_state_id")
        if source != previous or source not in states or target not in states or step.get("post") != states[target]:
            raise ValueError(f"{trace_id}: malformed step {index}")
        expected_present = kind == "positive" or index + 1 < len(steps)
        if (((source, action, target) in edges) != expected_present):
            raise ValueError(f"{trace_id}: exact edge presence differs at step {index}")
        if kind == "negative" and index + 1 == len(steps):
            valid = rejection.get("valid_target_state_id")
            if valid not in states or (source, action, valid) not in edges:
                raise ValueError(f"{trace_id}: exact valid counterpart is absent")
        rendered.append({
            "action": action, "arguments": [], "pre": states[source], "post": states[target],
        })
        previous = target
    result: dict[str, Any] = {
        "witness_id": trace_id, "kind": kind,
        "description": ("Machine-extracted exact path using source-proven nullary actions."
                        if kind == "positive" else
                        "Exact nullary action with an absent final projected target."),
        "steps": rendered, "config": "small", "machine_validated": False,
        "audit_result_digest": None,
    }
    if audit_records is not None:
        record = audit_records.get(trace_id)
        if not isinstance(record, dict) or record.get("validated") is not True:
            raise ValueError(f"{trace_id}: successful replay record is absent")
        result["machine_validated"] = True
        result["audit_result_digest"] = record.get("result_digest")
    return result


def build(task_id: str, *, include_audit: bool) -> dict[str, Any]:
    task_paths = paths(task_id)
    positive, negative, states, edges = graph_parts(task_id)
    audit_records = None
    if include_audit:
        audit = load_json(task_paths["audit"])
        if (
            audit.get("task_id") != task_id
            or audit.get("inputs", {}).get("positive_trace_basis_sha256") != sha256(task_paths["positive"])
            or audit.get("inputs", {}).get("negative_trace_basis_sha256") != sha256(task_paths["negative"])
        ):
            raise ValueError("replay audit is not bound to current traces")
        audit_records = audit.get("records")
        if not isinstance(audit_records, dict):
            raise ValueError("replay audit records are absent")
    witnesses = [
        render_witness(item, kind=kind, states=states, edges=edges, audit_records=audit_records)
        for kind, collection in (("positive", positive.get("positive_traces", [])),
                                 ("negative", negative.get("negative_traces", [])))
        for item in collection
    ]
    if len(witnesses) < 40 or sum(item["kind"] == "positive" for item in witnesses) < 20 or sum(
        item["kind"] == "negative" for item in witnesses
    ) < 20:
        raise ValueError("replay corpus requires at least 20 positive and 20 negative traces")
    corpus = {"schema_version": "1.0", "task_id": task_id, "witnesses": witnesses}
    TraceCorpus.model_validate(corpus)
    return corpus


def rendered(task_id: str, *, include_audit: bool) -> bytes:
    return yaml.safe_dump(build(task_id, include_audit=include_audit), sort_keys=False, width=120).encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--without-audit", action="store_true")
    args = parser.parse_args()
    task_paths = paths(args.task_id)
    content = rendered(
        args.task_id,
        include_audit=task_paths["audit"].is_file() and not args.without_audit,
    )
    if args.check:
        if not task_paths["output"].is_file() or task_paths["output"].read_bytes() != content:
            raise SystemExit(f"stale exact nullary trace corpus: {task_paths['output'].relative_to(ROOT)}")
    else:
        task_paths["output"].write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
