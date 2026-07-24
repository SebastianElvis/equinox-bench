#!/usr/bin/env python3
"""Convert exact cigarette-smokers graph traces to replay witnesses."""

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


TASK_ID = "cigarette-smokers-synchronization"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
AUDIT = PACKAGE / "trace-replay-audit.json"
OUTPUT = PACKAGE / "trace-corpus.yaml"
INGREDIENTS = ("matches_OF_INGREDIENT", "paper_OF_INGREDIENT", "tobacco_OF_INGREDIENT")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path}")
    return value


def replay_expression(name: str, expression: str) -> str:
    if name == "dealer":
        if expression != "{}":
            members = re.findall(r'"([^"]+)"', expression)
            if len(members) != 2 or len(set(members)) != 2 or not set(members) < set(INGREDIENTS):
                raise ValueError("dealer is not an exact rendered ingredient offer")
        return expression
    if name != "smokers":
        raise ValueError(f"unexpected observable variable: {name}")
    pairs = re.findall(
        r"([a-z]+_OF_INGREDIENT)\s*\|->\s*(\[smoking\s*\|->\s*(?:TRUE|FALSE)\])",
        expression,
    )
    values = {ingredient: value for ingredient, value in pairs}
    if len(pairs) != 3 or set(values) != set(INGREDIENTS):
        raise ValueError("smokers is not the exact rendered three-key function")
    domain = "{" + ", ".join(f'\"{item}\"' for item in INGREDIENTS) + "}"
    branches = " [] ".join(
        f'r = "{item}" -> {values[item]}' for item in INGREDIENTS
    )
    return f"[r \\in {domain} |-> CASE {branches}]"


def build(*, include_audit: bool) -> dict[str, Any]:
    positive = load_json(POSITIVE)
    negative = load_json(NEGATIVE)
    if positive.get("task_id") != TASK_ID or negative.get("task_id") != TASK_ID:
        raise ValueError("trace basis task differs")
    if negative.get("provenance", {}).get("positive_trace_basis", {}).get("sha256") != sha256(POSITIVE):
        raise ValueError("negative basis is not bound to the positive basis")
    graph = positive.get("projected_graph", {})
    variables = positive.get("projection", {}).get("variables")
    raw_states = graph.get("states")
    if variables != ["smokers", "dealer"] or not isinstance(raw_states, list):
        raise ValueError("exact observable projection differs")
    states = {item["state_id"]: item["values"] for item in raw_states}
    if len(states) != len(raw_states) or len(states) != 6:
        raise ValueError("exact state inventory differs")
    raw_edges = graph.get("edges")
    if not isinstance(raw_edges, list):
        raise ValueError("exact edge inventory is absent")
    edges = {(item["from_state_id"], item["action"], item["to_state_id"]) for item in raw_edges}
    if len(edges) != len(raw_edges) or len(edges) != 12:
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
        for index, step in enumerate(steps):
            source = step.get("from_state_id")
            target = step.get("to_state_id")
            action = step.get("action")
            post = step.get("post")
            if source != prior or source not in states or target not in states or post != states[target]:
                raise ValueError(f"{trace_id}: disconnected or non-exact step {index}")
            present = (source, action, target) in edges
            expected = kind == "positive" or index + 1 < len(steps)
            if present != expected:
                raise ValueError(f"{trace_id}: exact edge presence differs at step {index}")
            rendered_steps.append({
                "action": action, "arguments": [],
                "pre": {name: replay_expression(name, states[source][name]) for name in variables},
                "post": {name: replay_expression(name, post[name]) for name in variables},
            })
            prior = target
        item: dict[str, Any] = {
            "witness_id": trace_id, "kind": kind,
            "description": ("Machine-extracted exact labelled source path."
                            if kind == "positive" else
                            "Exact labelled prefix with an absent final projected target."),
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
            raise SystemExit(f"stale cigarette-smokers trace corpus: {OUTPUT.relative_to(ROOT)}")
    else:
        OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
