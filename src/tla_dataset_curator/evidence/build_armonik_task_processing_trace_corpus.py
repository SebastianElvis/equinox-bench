#!/usr/bin/env python3
"""Convert exact ArmoniK task-processing graph traces to replay witnesses."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.traces import TraceCorpus  # noqa: E402


TASK_ID = "armonik-task-processing-1"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
AUDIT = PACKAGE / "trace-replay-audit.json"
OUTPUT = PACKAGE / "trace-corpus.yaml"
TASKS = ("t", "u", "v")
TRANSITIONS = {
    "RegisterTasks": {"TASK_UNKNOWN": "TASK_REGISTERED"},
    "StageTasks": {"TASK_REGISTERED": "TASK_STAGED"},
    "DiscardTasks": {"TASK_REGISTERED": "TASK_PROCESSED", "TASK_STAGED": "TASK_PROCESSED"},
    "AssignTasks": {"TASK_STAGED": "TASK_ASSIGNED"},
    "ReleaseTasks": {"TASK_ASSIGNED": "TASK_STAGED"},
    "ProcessTasks": {"TASK_ASSIGNED": "TASK_PROCESSED"},
    "FinalizeTasks": {"TASK_PROCESSED": "TASK_FINALIZED"},
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path}")
    return value


def task_function(expression: str) -> dict[str, str]:
    pairs = re.findall(r"\b(t|u|v)\s*:>\s*\"(TASK_[A-Z]+)\"", expression)
    result = dict(pairs)
    if len(pairs) != 3 or set(result) != set(TASKS):
        raise ValueError("taskState is not the exact three-task TLC rendering")
    return result


def action_arguments(action: str, pre: str, valid_post: str) -> list[str]:
    before = task_function(pre)
    after = task_function(valid_post)
    if action == "Terminating":
        if before != after or any(value in {"TASK_ASSIGNED", "TASK_PROCESSED"}
                                   for value in before.values()):
            raise ValueError("Terminating edge differs from the exact source definition")
        return []
    allowed = TRANSITIONS.get(action)
    if allowed is None:
        raise ValueError(f"unknown exact source action: {action}")
    changed = []
    for task in TASKS:
        if before[task] == after[task]:
            continue
        if allowed.get(before[task]) != after[task]:
            raise ValueError(f"{action} edge differs from the exact source definition")
        changed.append(task)
    if not changed:
        raise ValueError(f"{action} has an empty exact task-set argument")
    return ["{" + ", ".join(changed) + "}"]


def build(*, include_audit: bool) -> dict[str, Any]:
    positive = load_json(POSITIVE)
    negative = load_json(NEGATIVE)
    if positive.get("task_id") != TASK_ID or negative.get("task_id") != TASK_ID:
        raise ValueError("trace basis task differs")
    if negative.get("provenance", {}).get("positive_trace_basis", {}).get("sha256") != sha256(POSITIVE):
        raise ValueError("negative basis is not bound to the positive basis")
    variables = positive.get("projection", {}).get("variables")
    graph = positive.get("projected_graph", {})
    raw_states = graph.get("states")
    if variables != ["taskState"] or not isinstance(raw_states, list):
        raise ValueError("exact observable projection differs")
    states = {item["state_id"]: item["values"] for item in raw_states}
    if len(states) != len(raw_states) or len(states) != 216:
        raise ValueError("exact state inventory differs")
    raw_edges = graph.get("edges")
    if not isinstance(raw_edges, list):
        raise ValueError("exact edge inventory is absent")
    edges = {(item["from_state_id"], item["action"], item["to_state_id"]) for item in raw_edges}
    if len(edges) != len(raw_edges) or len(edges) != 1122:
        raise ValueError("exact edge inventory differs")
    audit_records = None
    if include_audit:
        audit = load_json(AUDIT)
        inputs = audit.get("inputs", {})
        if (inputs.get("positive_trace_basis_sha256") != sha256(POSITIVE)
                or inputs.get("negative_trace_basis_sha256") != sha256(NEGATIVE)):
            raise ValueError("replay audit trace hashes differ")
        audit_records = audit.get("records")
        if not isinstance(audit_records, dict):
            raise ValueError("replay audit records are absent")

    def witness(raw: dict[str, Any], kind: str) -> dict[str, Any]:
        trace_id = raw.get("trace_id")
        initial = raw.get("initial_state_id")
        steps = raw.get("steps")
        if not isinstance(trace_id, str) or initial not in states or not isinstance(steps, list) or not steps:
            raise ValueError("trace identity, initial state, or steps differ")
        prior = initial
        rendered_steps = []
        rejection = raw.get("expected_rejection", {})
        for index, step in enumerate(steps):
            source = step.get("from_state_id")
            target = step.get("to_state_id")
            action = step.get("action")
            post = step.get("post")
            if source != prior or source not in states or target not in states or post != states[target]:
                raise ValueError(f"{trace_id}: disconnected or non-exact step {index}")
            expected = kind == "positive" or index + 1 < len(steps)
            if ((source, action, target) in edges) != expected:
                raise ValueError(f"{trace_id}: exact edge presence differs at step {index}")
            valid_target = target
            if kind == "negative" and index + 1 == len(steps):
                valid_target = rejection.get("valid_target_state_id")
                if valid_target not in states or (source, action, valid_target) not in edges:
                    raise ValueError(f"{trace_id}: exact valid counterpart is absent")
            rendered_steps.append({
                "action": action,
                "arguments": action_arguments(
                    action, states[source]["taskState"], states[valid_target]["taskState"]
                ),
                "pre": {"taskState": states[source]["taskState"]},
                "post": {"taskState": post["taskState"]},
            })
            prior = target
        item: dict[str, Any] = {
            "witness_id": trace_id, "kind": kind,
            "description": ("Machine-extracted exact labelled source path with derived task-set arguments."
                            if kind == "positive" else
                            "Exact labelled prefix and task-set arguments with an absent final target."),
            "steps": rendered_steps, "config": "small", "machine_validated": False,
            "audit_result_digest": None,
        }
        if audit_records is not None:
            record = audit_records.get(trace_id)
            if not isinstance(record, dict) or record.get("validated") is not True:
                raise ValueError(f"{trace_id}: successful replay record is absent")
            item["machine_validated"] = True
            item["audit_result_digest"] = record.get("result_digest")
        return item

    witnesses = [witness(item, "positive") for item in positive.get("positive_traces", [])]
    witnesses += [witness(item, "negative") for item in negative.get("negative_traces", [])]
    if (len(witnesses) != 40 or len({item["witness_id"] for item in witnesses}) != 40
            or sum(item["kind"] == "positive" for item in witnesses) != 20):
        raise ValueError("expected 20 positive and 20 negative unique traces")
    corpus = {"schema_version": "1.0", "task_id": TASK_ID, "witnesses": witnesses}
    TraceCorpus.model_validate(corpus)
    return corpus


def rendered(*, include_audit: bool) -> bytes:
    return yaml.safe_dump(build(include_audit=include_audit), sort_keys=False, width=120).encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--without-audit", action="store_true")
    args = parser.parse_args()
    content = rendered(include_audit=not args.without_audit and AUDIT.is_file())
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != content:
            raise SystemExit(f"stale ArmoniK trace corpus: {OUTPUT.relative_to(ROOT)}")
    else:
        OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
