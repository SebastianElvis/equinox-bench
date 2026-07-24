#!/usr/bin/env python3
"""Convert exact reusable-barrier graph traces to replay witnesses."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.traces import TraceCorpus  # noqa: E402


TASK_ID = "reusable-thread-barrier-core"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
AUDIT = PACKAGE / "trace-replay-audit.json"
OUTPUT = PACKAGE / "trace-corpus.yaml"
PC_RE = re.compile(
    r'^<<\s*"(b[01])"\s*,\s*"(b[01])"\s*,\s*"(b[01])"\s*,\s*'
    r'"(b[01])"\s*,\s*"(b[01])"\s*,\s*"(b[01])"\s*>>$'
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path}")
    return value


def pc_sequence(expression: str) -> tuple[str, ...]:
    match = PC_RE.fullmatch(expression)
    if match is None:
        raise ValueError("pc is not the exact six-process TLC sequence rendering")
    return match.groups()


def action_arguments(action: str, pre: str, valid_post: str) -> list[str]:
    """Infer arguments only from an exact labelled source edge."""
    before = pc_sequence(pre)
    after = pc_sequence(valid_post)
    changed = [index for index, pair in enumerate(zip(before, after), 1) if pair[0] != pair[1]]
    if action == "b0":
        if len(changed) != 1:
            raise ValueError("b0 edge must change exactly one process")
        process = changed[0]
        if before[process - 1] != "b0" or after[process - 1] != "b1":
            raise ValueError("b0 edge differs from the exact source definition")
        return [str(process)]
    if action == "b1":
        if before != ("b1",) * 6 or after != ("b0",) * 6:
            raise ValueError("b1 edge differs from the exact source definition")
        return []
    raise ValueError(f"unknown exact source action: {action}")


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
    if variables != ["pc"] or not isinstance(raw_states, list):
        raise ValueError("exact observable projection differs")
    states = {item["state_id"]: item["values"] for item in raw_states}
    if len(states) != len(raw_states) or len(states) != 64:
        raise ValueError("exact state inventory differs")
    raw_edges = graph.get("edges")
    if not isinstance(raw_edges, list):
        raise ValueError("exact edge inventory is absent")
    edges = {(item["from_state_id"], item["action"], item["to_state_id"]) for item in raw_edges}
    if len(edges) != len(raw_edges) or len(edges) != 193:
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
                "arguments": action_arguments(action, states[source]["pc"], states[valid_target]["pc"]),
                "pre": {"pc": states[source]["pc"]},
                "post": {"pc": post["pc"]},
            })
            prior = target
        item: dict[str, Any] = {
            "witness_id": trace_id,
            "kind": kind,
            "description": (
                "Machine-extracted exact labelled source path with arguments derived from its edges."
                if kind == "positive" else
                "Exact labelled prefix and derived arguments with an absent final target."
            ),
            "steps": rendered_steps,
            "config": "small",
            "machine_validated": False,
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
            raise SystemExit(f"stale barrier trace corpus: {OUTPUT.relative_to(ROOT)}")
    else:
        OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
