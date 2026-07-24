#!/usr/bin/env python3
"""Convert exact KAME orphan-chain graph witnesses to replay traces."""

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


TASK_ID = "kame-separate-counts-orphan-chain"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
AUDIT = PACKAGE / "trace-replay-audit.json"
OUTPUT = PACKAGE / "trace-corpus.yaml"
SOURCE = PACKAGE / "upstream/kamepoolalloc/tests/tlaplus/OrphanChain_pathB.tla"
CONFIG = PACKAGE / "analysis/semantic-validation/config.cfg"
NODES = ("n1", "n2", "n3")
VARIABLES = (
    "bad_release", "filled", "gen", "head", "nxt", "owned", "pushes", "released",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path}")
    return value


def function_value(expression: str) -> dict[str, str]:
    pairs = re.findall(r"(?:\(\s*)?(n[123])\s*:>\s*([^@()\s]+)", expression)
    result = dict(pairs)
    if set(result) != set(NODES) or len(pairs) != len(NODES):
        raise ValueError(f"not an exact three-node function rendering: {expression}")
    return result


def source_signatures() -> dict[str, list[str]]:
    text = SOURCE.read_text(encoding="utf-8")
    expected = {
        "Adopt": ["n"], "Alloc": ["n"], "Free": ["n"], "HeadAdvance": [],
        "OwnerExitEmpty": ["n"], "OwnerExitNonEmpty": ["n"], "Release": ["n"],
        "SweepRelink": ["p"],
    }
    found = {
        name: [part.strip() for part in raw.split(",") if part.strip()]
        for name, raw in re.findall(r"(?m)^([A-Za-z][A-Za-z0-9_]*)\(([^)]*)\)\s*==", text)
        if name in expected
    }
    if re.search(r"(?m)^HeadAdvance\s*==", text) is not None:
        found["HeadAdvance"] = []
    if found != expected:
        raise ValueError("exact source action signatures differ")
    return found


def replay_expression(expression: str) -> str:
    """Use the source constant NIL instead of TLC's displayed model value."""
    return re.sub(r"\bnil\b", "NIL", expression)


def changed_only(pre: dict[str, str], post: dict[str, str], updates: dict[str, str]) -> bool:
    return all(post[name] == updates.get(name, pre[name]) for name in VARIABLES)


def update_function(expression: str, key: str, value: str) -> str:
    parsed = function_value(expression)
    parsed[key] = value
    return "(" + " @@ ".join(f"{node} :> {parsed[node]}" for node in NODES) + ")"


def chain_in(pre: dict[str, str], node: str) -> int:
    nxt = function_value(pre["nxt"])
    return sum(value == node for value in nxt.values()) + (pre["head"] == node)


def action_arguments(action: str, pre: dict[str, str], valid_post: dict[str, str]) -> list[str]:
    signatures = source_signatures()
    if action not in signatures:
        raise ValueError(f"unknown exact source action: {action}")
    if action == "HeadAdvance":
        expected = {"head": function_value(pre["nxt"])[pre["head"]]}
        if pre["head"] not in NODES or not changed_only(pre, valid_post, expected):
            raise ValueError("HeadAdvance edge does not match the exact source definition")
        return []

    filled = function_value(pre["filled"])
    owned = function_value(pre["owned"])
    released = function_value(pre["released"])
    nxt = function_value(pre["nxt"])
    candidates: list[str] = []
    for node in NODES:
        updates: dict[str, str] = {}
        enabled = False
        if action == "Alloc":
            enabled = owned[node] == "TRUE" and released[node] == "FALSE" and filled[node] == "0"
            updates = {"filled": update_function(pre["filled"], node, "1")}
        elif action == "Free":
            enabled = filled[node] == "1" and released[node] == "FALSE"
            updates = {"filled": update_function(pre["filled"], node, "0")}
        elif action == "OwnerExitEmpty":
            enabled = owned[node] == "TRUE" and filled[node] == "0" and released[node] == "FALSE"
            updates = {"owned": update_function(pre["owned"], node, "FALSE")}
        elif action == "OwnerExitNonEmpty":
            enabled = (
                owned[node] == "TRUE" and filled[node] == "1" and released[node] == "FALSE"
                and chain_in(pre, node) == 0 and int(pre["pushes"]) < 3
            )
            updates = {
                "owned": update_function(pre["owned"], node, "FALSE"),
                "nxt": update_function(pre["nxt"], node, pre["head"]),
                "head": node,
                "pushes": str(int(pre["pushes"]) + 1),
            }
        elif action == "SweepRelink":
            child = nxt[node]
            enabled = (
                child in NODES and released[node] == "FALSE" and released[child] == "FALSE"
                and filled[child] == "0"
            )
            if child in NODES:
                updates = {"nxt": update_function(pre["nxt"], node, nxt[child])}
        elif action == "Adopt":
            enabled = (
                int(pre["gen"]) < 1 and pre["head"] == node
                and released[node] == "FALSE" and owned[node] == "FALSE"
            )
            updates = {
                "owned": update_function(pre["owned"], node, "TRUE"),
                "head": nxt[node], "gen": str(int(pre["gen"]) + 1),
            }
        elif action == "Release":
            refcnt = (owned[node] == "TRUE") + chain_in(pre, node)
            enabled = released[node] == "FALSE" and refcnt == 0
            updates = {
                "released": update_function(pre["released"], node, "TRUE"),
                "nxt": update_function(pre["nxt"], node, "nil"),
                "bad_release": "TRUE" if pre["bad_release"] == "TRUE" or int(filled[node]) > 0 else "FALSE",
            }
        if enabled and changed_only(pre, valid_post, updates):
            candidates.append(node)
    if len(candidates) != 1:
        raise ValueError(f"{action} edge determines {len(candidates)} exact source arguments")
    return candidates


def exact_graph() -> tuple[dict[str, dict[str, str]], set[tuple[str, str, str]]]:
    positive = load_json(POSITIVE)
    variables = positive.get("projection", {}).get("variables")
    if variables != list(VARIABLES):
        raise ValueError("positive basis projection differs")
    raw_states = positive.get("projected_graph", {}).get("states", [])
    raw_edges = positive.get("projected_graph", {}).get("edges", [])
    states = {item["state_id"]: item["values"] for item in raw_states}
    edges = {(item["from_state_id"], item["action"], item["to_state_id"]) for item in raw_edges}
    if len(states) != 1944 or len(edges) != 7299:
        raise ValueError("exact graph inventory differs")
    return states, edges


def render_witness(
    raw: dict[str, Any], *, kind: str, states: dict[str, dict[str, str]],
    edges: set[tuple[str, str, str]], audit_records: dict[str, Any] | None,
) -> dict[str, Any]:
    trace_id, steps = raw.get("trace_id"), raw.get("steps")
    initial = raw.get("initial_state_id")
    if not isinstance(trace_id, str) or not isinstance(steps, list) or not steps:
        raise ValueError("trace lacks id or steps")
    if initial not in states or steps[0].get("from_state_id") != initial:
        raise ValueError(f"{trace_id}: invalid initial state")
    rendered = []
    previous = initial
    rejection = raw.get("expected_rejection", {})
    for index, step in enumerate(steps):
        source, target, action = step.get("from_state_id"), step.get("to_state_id"), step.get("action")
        if source != previous or source not in states or target not in states or step.get("post") != states[target]:
            raise ValueError(f"{trace_id}: malformed projected step {index}")
        expected_present = kind == "positive" or index + 1 < len(steps)
        if (((source, action, target) in edges) != expected_present):
            raise ValueError(f"{trace_id}: exact edge presence differs at step {index}")
        valid_target = target
        if kind == "negative" and index + 1 == len(steps):
            valid_target = rejection.get("valid_target_state_id")
            if valid_target not in states or (source, action, valid_target) not in edges:
                raise ValueError(f"{trace_id}: valid counterpart is absent")
        rendered.append({
            "action": action,
            "arguments": action_arguments(action, states[source], states[valid_target]),
            "pre": {name: replay_expression(value) for name, value in states[source].items()},
            "post": {name: replay_expression(value) for name, value in states[target].items()},
        })
        previous = target
    item: dict[str, Any] = {
        "witness_id": trace_id, "kind": kind,
        "description": ("Machine-extracted exact projected path with mechanically bound source action arguments."
                        if kind == "positive" else
                        "Exact source action arguments with an absent final projected target."),
        "steps": rendered, "config": "small", "machine_validated": False,
        "audit_result_digest": None,
    }
    if audit_records is not None:
        record = audit_records.get(trace_id)
        if not isinstance(record, dict) or record.get("validated") is not True:
            raise ValueError(f"{trace_id}: successful replay record is absent")
        item["machine_validated"] = True
        item["audit_result_digest"] = record.get("result_digest")
    return item


def build(*, include_audit: bool) -> dict[str, Any]:
    source_signatures()
    positive, negative = load_json(POSITIVE), load_json(NEGATIVE)
    if positive.get("task_id") != TASK_ID or negative.get("task_id") != TASK_ID:
        raise ValueError("trace task identity differs")
    if negative.get("provenance", {}).get("positive_trace_basis", {}).get("sha256") != sha256(POSITIVE):
        raise ValueError("negative basis is not bound to positive basis")
    states, edges = exact_graph()
    audit_records = None
    if include_audit:
        audit = load_json(AUDIT)
        inputs = audit.get("inputs", {})
        if inputs.get("positive_trace_basis_sha256") != sha256(POSITIVE) or inputs.get("negative_trace_basis_sha256") != sha256(NEGATIVE):
            raise ValueError("replay audit input hashes differ")
        audit_records = audit.get("records")
        if not isinstance(audit_records, dict):
            raise ValueError("replay audit records are absent")
    witnesses = [
        render_witness(item, kind=kind, states=states, edges=edges, audit_records=audit_records)
        for kind, collection in (("positive", positive.get("positive_traces", [])),
                                 ("negative", negative.get("negative_traces", [])))
        for item in collection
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
    content = rendered(include_audit=AUDIT.is_file() and not args.without_audit)
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != content:
            raise SystemExit(f"stale KAME trace corpus: {OUTPUT.relative_to(ROOT)}")
    else:
        OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
