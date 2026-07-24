#!/usr/bin/env python3
"""Convert synchronous-termination graph witnesses to candidate replay traces."""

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


TASK_ID = "synchronous-termination-abstraction"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
AUDIT = PACKAGE / "trace-replay-audit.json"
OUTPUT = PACKAGE / "trace-corpus.yaml"
SOURCE = PACKAGE / "upstream/specifications/ewd840/SyncTerminationDetection.tla"
CONFIG = PACKAGE / "analysis/semantic-validation/config.cfg"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path}")
    return value


def boolean_function(expression: str) -> dict[int, bool]:
    pairs = re.findall(r"(?m)^\s*(?:\(\s*)?(\d+)\s*:>\s*(TRUE|FALSE)", expression)
    result = {int(index): value == "TRUE" for index, value in pairs}
    if set(result) != set(range(7)) or len(pairs) != 7:
        raise ValueError("active is not the exact N=7 Boolean function rendering")
    return result


def replay_expression(name: str, expression: str) -> str:
    """Render TLC's function display as an equivalent parseable TLA+ value."""
    if name != "active":
        return expression
    values = boolean_function(expression)
    parts = [f"({index} :> {'TRUE' if values[index] else 'FALSE'})" for index in range(7)]
    return "(" + " @@ ".join(parts) + ")"


def source_signatures() -> dict[str, list[str]]:
    text = SOURCE.read_text(encoding="utf-8")
    signatures = {
        name: [part.strip() for part in raw.split(",") if part.strip()]
        for name, raw in re.findall(r"(?m)^([A-Za-z][A-Za-z0-9_]*)\(([^)]*)\)\s*==", text)
        if name in {"Terminate", "Wakeup"}
    }
    if signatures != {"Terminate": ["i"], "Wakeup": ["i", "j"]}:
        raise ValueError("source parameterized action signatures differ")
    if re.search(r"(?m)^DetectTermination\s*==", text) is None:
        raise ValueError("source DetectTermination definition is absent")
    return {**signatures, "DetectTermination": []}


def action_arguments(action: str, pre: dict[str, str], valid_post: dict[str, str]) -> list[str]:
    signatures = source_signatures()
    if action not in signatures:
        raise ValueError(f"unknown exact source action: {action}")
    before = boolean_function(pre["active"])
    after = boolean_function(valid_post["active"])
    if action == "DetectTermination":
        if any(before.values()) or before != after or valid_post["terminationDetected"] != "TRUE":
            raise ValueError("DetectTermination edge does not match the exact source definition")
        return []
    if action == "Terminate":
        candidates = []
        for i in range(7):
            expected = {**before, i: False}
            if before[i] and after == expected:
                candidates.append(i)
        if len(candidates) != 1:
            raise ValueError("Terminate edge does not determine one exact node argument")
        return [str(candidates[0])]
    candidates = []
    for i in range(7):
        for j in range(7):
            expected = {**before, j: True}
            if before[i] and after == expected and pre["terminationDetected"] == valid_post["terminationDetected"]:
                candidates.append((i, j))
    if not candidates:
        raise ValueError("Wakeup edge has no exact source argument pair")
    i, j = min(candidates)
    return [str(i), str(j)]


def exact_states(positive: dict[str, Any]) -> tuple[list[str], dict[str, dict[str, str]]]:
    variables = positive.get("projection", {}).get("variables")
    raw_states = positive.get("projected_graph", {}).get("states")
    if variables != ["active", "terminationDetected"] or not isinstance(raw_states, list):
        raise ValueError("positive basis projection differs")
    states = {item["state_id"]: item["values"] for item in raw_states}
    if len(states) != len(raw_states) or len(states) != 129:
        raise ValueError("exact state inventory differs")
    return variables, states


def render_witness(
    raw: dict[str, Any], *, kind: str, variables: list[str], states: dict[str, dict[str, str]],
    edges: set[tuple[str, str, str]], audit_records: dict[str, Any] | None,
) -> dict[str, Any]:
    trace_id = raw.get("trace_id")
    steps = raw.get("steps")
    initial = raw.get("initial_state_id")
    if not isinstance(trace_id, str) or not isinstance(steps, list) or not steps:
        raise ValueError("trace lacks id or steps")
    if initial not in states or steps[0].get("from_state_id") != initial:
        raise ValueError(f"{trace_id}: invalid initial state")
    rendered_steps = []
    previous = initial
    rejection = raw.get("expected_rejection", {})
    for index, step in enumerate(steps):
        source = step.get("from_state_id")
        target = step.get("to_state_id")
        action = step.get("action")
        post = step.get("post")
        if source != previous or source not in states or target not in states or post != states[target]:
            raise ValueError(f"{trace_id}: malformed projected step {index}")
        edge = (source, action, target)
        expected_present = kind == "positive" or index + 1 < len(steps)
        if (edge in edges) != expected_present:
            raise ValueError(f"{trace_id}: exact edge presence differs at step {index}")
        valid_target = target
        if kind == "negative" and index + 1 == len(steps):
            valid_target = rejection.get("valid_target_state_id")
            if valid_target not in states or (source, action, valid_target) not in edges:
                raise ValueError(f"{trace_id}: valid counterpart edge is absent")
        rendered_steps.append({
            "action": action,
            "arguments": action_arguments(action, states[source], states[valid_target]),
            "pre": {name: replay_expression(name, states[source][name]) for name in variables},
            "post": {name: replay_expression(name, post[name]) for name in variables},
        })
        previous = target
    item: dict[str, Any] = {
        "witness_id": trace_id, "kind": kind,
        "description": ("Machine-extracted exact projected path with mechanically bound source action arguments."
                        if kind == "positive" else
                        "Exact action arguments with an absent final projected target."),
        "steps": rendered_steps, "config": "small", "machine_validated": False,
        "audit_result_digest": None,
    }
    if audit_records is not None:
        record = audit_records.get(trace_id)
        if not isinstance(record, dict) or record.get("validated") is not True:
            raise ValueError(f"{trace_id}: successful replay audit is absent")
        item["machine_validated"] = True
        item["audit_result_digest"] = record.get("result_digest")
    return item


def build(*, include_audit: bool) -> dict[str, Any]:
    positive = load_json(POSITIVE)
    negative = load_json(NEGATIVE)
    if positive.get("task_id") != TASK_ID or negative.get("task_id") != TASK_ID:
        raise ValueError("trace task identity differs")
    if negative.get("provenance", {}).get("positive_trace_basis", {}).get("sha256") != sha256(POSITIVE):
        raise ValueError("negative basis is not bound to positive basis")
    variables, states = exact_states(positive)
    raw_edges = positive.get("projected_graph", {}).get("edges", [])
    edges = {(item["from_state_id"], item["action"], item["to_state_id"]) for item in raw_edges}
    if len(edges) != len(raw_edges) or len(edges) != 1025:
        raise ValueError("exact edge inventory differs")
    audit_records = None
    if include_audit:
        audit = load_json(AUDIT)
        if (
            audit.get("inputs", {}).get("positive_trace_basis_sha256") != sha256(POSITIVE)
            or audit.get("inputs", {}).get("negative_trace_basis_sha256") != sha256(NEGATIVE)
        ):
            raise ValueError("replay audit input hashes differ")
        audit_records = audit.get("records")
        if not isinstance(audit_records, dict):
            raise ValueError("replay audit records are absent")
    witnesses = [
        render_witness(item, kind="positive", variables=variables, states=states, edges=edges,
                       audit_records=audit_records)
        for item in positive.get("positive_traces", [])
    ] + [
        render_witness(item, kind="negative", variables=variables, states=states, edges=edges,
                       audit_records=audit_records)
        for item in negative.get("negative_traces", [])
    ]
    if len(witnesses) != 40 or len({item["witness_id"] for item in witnesses}) != 40:
        raise ValueError("expected 40 unique replay witnesses")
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
            raise SystemExit(f"stale trace corpus: {OUTPUT.relative_to(ROOT)}")
    else:
        OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
