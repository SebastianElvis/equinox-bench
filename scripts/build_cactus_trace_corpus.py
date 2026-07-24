#!/usr/bin/env python3
"""Convert Cactus machine-derived projected traces to the replay schema."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.traces import TraceCorpus  # noqa: E402


TASK_ID = "cactus-double-buffer"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
AUDIT = PACKAGE / "trace-replay-audit.json"
OUTPUT = PACKAGE / "trace-corpus.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path}")
    return value


def exact_states(positive: dict[str, Any]) -> tuple[list[str], dict[str, dict[str, str]]]:
    projection = positive.get("projection", {}).get("variables")
    states = positive.get("projected_graph", {}).get("states")
    if not isinstance(projection, list) or not projection or not isinstance(states, list):
        raise ValueError("positive basis lacks the exact projected graph")
    if len(projection) != len(set(projection)):
        raise ValueError("projection contains duplicate variables")
    result: dict[str, dict[str, str]] = {}
    for state in states:
        if not isinstance(state, dict):
            raise ValueError("projected graph state is not a mapping")
        state_id = state.get("state_id")
        values = state.get("values")
        if not isinstance(state_id, str) or not isinstance(values, dict):
            raise ValueError("projected graph state lacks id or values")
        if set(values) != set(projection) or not all(
            isinstance(value, str) for value in values.values()
        ):
            raise ValueError(f"{state_id}: projected state is incomplete")
        if state_id in result:
            raise ValueError(f"duplicate projected state: {state_id}")
        result[state_id] = values
    return projection, result


def witness(
    raw: dict[str, Any],
    *,
    kind: str,
    variables: list[str],
    states: dict[str, dict[str, str]],
    edges: set[tuple[str, str, str]],
    audit_records: dict[str, Any] | None,
) -> dict[str, Any]:
    trace_id = raw.get("trace_id")
    steps = raw.get("steps")
    initial = raw.get("initial_state_id")
    if not isinstance(trace_id, str) or not isinstance(steps, list) or not steps:
        raise ValueError("trace lacks id or steps")
    if initial not in states or steps[0].get("from_state_id") != initial:
        raise ValueError(f"{trace_id}: initial state is not the first source")
    rendered_steps = []
    prior_target = initial
    for index, step in enumerate(steps):
        source = step.get("from_state_id")
        target = step.get("to_state_id")
        action = step.get("action")
        post = step.get("post")
        if source != prior_target:
            raise ValueError(f"{trace_id}: disconnected step {index}")
        if source not in states or not isinstance(action, str) or not isinstance(post, dict):
            raise ValueError(f"{trace_id}: malformed step {index}")
        if set(post) != set(variables) or not all(
            isinstance(value, str) for value in post.values()
        ):
            raise ValueError(f"{trace_id}: incomplete post-state at step {index}")
        if target not in states or post != states[target]:
            raise ValueError(f"{trace_id}: target differs from exact projected graph")
        edge = (source, action, target)
        expected_present = kind == "positive" or index + 1 < len(steps)
        if (edge in edges) != expected_present:
            relation = "present" if expected_present else "absent"
            raise ValueError(f"{trace_id}: step {index} is not {relation} in the exact graph")
        rendered_steps.append(
            {
                "action": action,
                "arguments": [],
                "pre": {name: states[source][name] for name in variables},
                "post": {name: post[name] for name in variables},
            }
        )
        prior_target = target
    item: dict[str, Any] = {
        "witness_id": trace_id,
        "kind": kind,
        "description": (
            "Machine-extracted exact projected path."
            if kind == "positive"
            else "Machine-derived exact prefix with an absent final projected transition."
        ),
        "steps": rendered_steps,
        "config": "small",
        "machine_validated": False,
        "audit_result_digest": None,
    }
    if audit_records is not None:
        record = audit_records.get(trace_id)
        if not isinstance(record, dict) or record.get("validated") is not True:
            raise ValueError(f"{trace_id}: missing successful replay audit")
        digest = record.get("result_digest")
        if not isinstance(digest, str):
            raise ValueError(f"{trace_id}: replay audit lacks result digest")
        item["machine_validated"] = True
        item["audit_result_digest"] = digest
    return item


def build(*, include_audit: bool) -> dict[str, Any]:
    positive = load_json(POSITIVE)
    negative = load_json(NEGATIVE)
    if positive.get("task_id") != TASK_ID or negative.get("task_id") != TASK_ID:
        raise ValueError("trace basis task identity differs")
    expected_positive = negative.get("provenance", {}).get("positive_trace_basis", {})
    if expected_positive.get("sha256") != sha256(POSITIVE):
        raise ValueError("negative basis is not bound to the current positive basis")
    variables, states = exact_states(positive)
    raw_edges = positive.get("projected_graph", {}).get("edges")
    if not isinstance(raw_edges, list):
        raise ValueError("positive basis lacks exact projected edges")
    edges = {
        (item.get("from_state_id"), item.get("action"), item.get("to_state_id"))
        for item in raw_edges
        if isinstance(item, dict)
    }
    if len(edges) != len(raw_edges) or not all(
        all(isinstance(part, str) for part in edge) for edge in edges
    ):
        raise ValueError("projected edges are malformed or duplicated")
    audit_records = None
    if include_audit:
        audit = load_json(AUDIT)
        inputs = audit.get("inputs", {})
        if inputs.get("positive_trace_basis_sha256") != sha256(POSITIVE):
            raise ValueError("audit positive basis digest differs")
        if inputs.get("negative_trace_basis_sha256") != sha256(NEGATIVE):
            raise ValueError("audit negative basis digest differs")
        audit_records = audit.get("records")
        if not isinstance(audit_records, dict):
            raise ValueError("audit lacks records")
    witnesses = [
        witness(
            item,
            kind="positive",
            variables=variables,
            states=states,
            edges=edges,
            audit_records=audit_records,
        )
        for item in positive.get("positive_traces", [])
    ] + [
        witness(
            item,
            kind="negative",
            variables=variables,
            states=states,
            edges=edges,
            audit_records=audit_records,
        )
        for item in negative.get("negative_traces", [])
    ]
    if len(witnesses) != 40 or len({item["witness_id"] for item in witnesses}) != 40:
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
    include_audit = not args.without_audit and AUDIT.is_file()
    content = rendered(include_audit=include_audit)
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != content:
            raise SystemExit(f"stale trace corpus: {OUTPUT.relative_to(ROOT)}")
        return 0
    OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
