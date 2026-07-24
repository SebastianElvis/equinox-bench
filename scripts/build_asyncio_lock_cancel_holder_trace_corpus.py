#!/usr/bin/env python3
"""Convert exact asyncio lock graph witnesses to candidate replay traces."""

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


TASK_ID = "asyncio-lock-cancel-holder-bug"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
AUDIT = PACKAGE / "trace-replay-audit.json"
OUTPUT = PACKAGE / "trace-corpus.yaml"
SOURCE = PACKAGE / "upstream/asyncio-lock/step1.tla"
TASKS = ("Task1", "Task2", "Task3")
VARIABLES = ("lockState", "taskStates", "waiters")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path}")
    return value


def source_signatures() -> dict[str, list[str]]:
    text = SOURCE.read_text(encoding="utf-8")
    expected = {
        "Acquire": ["task"],
        "Release": ["task"],
        "WakeUp": ["task"],
        "Cancel": ["task"],
        "Finished": [],
    }
    found = {
        name: [part.strip() for part in raw.split(",") if part.strip()]
        for name, raw in re.findall(
            r"(?m)^([A-Za-z][A-Za-z0-9_]*)\(([^)]*)\)\s*==", text
        )
        if name in expected
    }
    if re.search(r"(?m)^Finished\s*==", text) is not None:
        found["Finished"] = []
    if found != expected:
        raise ValueError("exact source action signatures differ")
    return found


def task_states(expression: str) -> dict[str, str]:
    pairs = re.findall(r"(Task[123])\s*:>\s*([A-Za-z][A-Za-z0-9_]*)", expression)
    result = dict(pairs)
    if len(pairs) != len(TASKS) or set(result) != set(TASKS):
        raise ValueError(f"not an exact three-task function: {expression}")
    return result


def task_state_expression(values: dict[str, str]) -> str:
    return "(" + " @@ ".join(f"{task} :> {values[task]}" for task in TASKS) + ")"


def waiter_sequence(expression: str) -> list[str]:
    match = re.fullmatch(r"<<\s*(.*?)\s*>>", expression)
    if match is None:
        raise ValueError(f"not an exact waiter sequence: {expression}")
    body = match.group(1)
    result = [] if not body else [part.strip() for part in body.split(",")]
    if any(task not in TASKS for task in result):
        raise ValueError(f"waiter sequence has an unknown task: {expression}")
    return result


def sequence_expression(values: list[str]) -> str:
    return "<<" + ", ".join(values) + ">>"


def changed_only(
    pre: dict[str, str], post: dict[str, str], updates: dict[str, str]
) -> bool:
    return all(post[name] == updates.get(name, pre[name]) for name in VARIABLES)


def action_arguments(
    action: str, pre: dict[str, str], valid_post: dict[str, str]
) -> list[str]:
    """Recover one exact source argument that realizes the recorded edge."""
    signatures = source_signatures()
    if action not in signatures:
        raise ValueError(f"unknown exact source action: {action}")
    states = task_states(pre["taskStates"])
    waiters = waiter_sequence(pre["waiters"])
    if action == "Finished":
        enabled = all(states[task] in {"done", "canceled"} for task in TASKS)
        if not enabled or not changed_only(pre, valid_post, {}):
            raise ValueError("Finished edge does not match the exact source")
        return []

    candidates: list[str] = []
    for task in TASKS:
        updated_states = dict(states)
        updates: dict[str, str] = {}
        enabled = False
        if action == "Acquire":
            enabled = (
                all(states[item] != "wakeup" for item in TASKS)
                and states[task] == "running"
            )
            if not waiters and pre["lockState"] == "unlocked":
                updated_states[task] = "acquired"
                updates = {
                    "taskStates": task_state_expression(updated_states),
                    "lockState": "locked",
                }
            else:
                updated_states[task] = "waiting"
                updates = {
                    "taskStates": task_state_expression(updated_states),
                    "waiters": sequence_expression([*waiters, task]),
                }
        elif action == "Release":
            enabled = states[task] == "acquired" and pre["lockState"] == "locked"
            uncanceled = [item for item in waiters if states[item] != "canceled"]
            updated_states[task] = "done"
            if uncanceled:
                updated_states[uncanceled[0]] = "wakeup"
            updates = {
                "taskStates": task_state_expression(updated_states),
                "lockState": "unlocked",
            }
        elif action == "WakeUp":
            enabled = states[task] == "wakeup" and pre["lockState"] == "unlocked"
            updated_states[task] = "acquired"
            updates = {
                "taskStates": task_state_expression(updated_states),
                "lockState": "locked",
                "waiters": sequence_expression(
                    [item for item in waiters if item != task]
                ),
            }
        elif action == "Cancel":
            enabled = True
            updated_states[task] = "canceled"
            updates = {"taskStates": task_state_expression(updated_states)}
        if enabled and changed_only(pre, valid_post, updates):
            candidates.append(task)
    if not candidates:
        raise ValueError(f"{action} edge has no exact source argument")
    return [candidates[0]]


def exact_graph() -> tuple[
    dict[str, dict[str, str]], set[tuple[str, str, str]]
]:
    positive = load_json(POSITIVE)
    variables = positive.get("projection", {}).get("variables")
    if variables != list(VARIABLES):
        raise ValueError("positive basis projection differs")
    raw_states = positive.get("projected_graph", {}).get("states", [])
    raw_edges = positive.get("projected_graph", {}).get("edges", [])
    states = {item["state_id"]: item["values"] for item in raw_states}
    edges = {
        (item["from_state_id"], item["action"], item["to_state_id"])
        for item in raw_edges
    }
    if len(states) != 295 or len(edges) != 1049:
        raise ValueError("exact projected graph inventory differs")
    return states, edges


def render_witness(
    raw: dict[str, Any],
    *,
    kind: str,
    states: dict[str, dict[str, str]],
    edges: set[tuple[str, str, str]],
    audit_records: dict[str, Any] | None,
) -> dict[str, Any]:
    trace_id = raw.get("trace_id")
    steps = raw.get("steps")
    initial = raw.get("initial_state_id")
    if not isinstance(trace_id, str) or not isinstance(steps, list) or not steps:
        raise ValueError("trace lacks an id or steps")
    if initial not in states or steps[0].get("from_state_id") != initial:
        raise ValueError(f"{trace_id}: invalid initial state")
    previous = initial
    rejection = raw.get("expected_rejection", {})
    rendered_steps = []
    for index, step in enumerate(steps):
        source = step.get("from_state_id")
        target = step.get("to_state_id")
        action = step.get("action")
        if (
            source != previous
            or source not in states
            or target not in states
            or step.get("post") != states[target]
        ):
            raise ValueError(f"{trace_id}: malformed projected step {index}")
        expected_present = kind == "positive" or index + 1 < len(steps)
        if ((source, action, target) in edges) != expected_present:
            raise ValueError(f"{trace_id}: exact edge presence differs at step {index}")
        valid_target = target
        if kind == "negative" and index + 1 == len(steps):
            valid_target = rejection.get("valid_target_state_id")
            if valid_target not in states or (source, action, valid_target) not in edges:
                raise ValueError(f"{trace_id}: valid final counterpart is absent")
        rendered_steps.append(
            {
                "action": action,
                "arguments": action_arguments(
                    action, states[source], states[valid_target]
                ),
                "pre": states[source],
                "post": states[target],
            }
        )
        previous = target
    item: dict[str, Any] = {
        "witness_id": trace_id,
        "kind": kind,
        "description": (
            "Machine-extracted exact source path with mechanically recovered task arguments."
            if kind == "positive"
            else "Exact source prefix with the same task argument and an absent final target."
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


def build(*, include_audit: bool) -> dict[str, Any]:
    source_signatures()
    positive = load_json(POSITIVE)
    negative = load_json(NEGATIVE)
    if positive.get("task_id") != TASK_ID or negative.get("task_id") != TASK_ID:
        raise ValueError("trace task identity differs")
    expected_positive_hash = negative.get("provenance", {}).get(
        "positive_trace_basis", {}
    ).get("sha256")
    if expected_positive_hash != sha256(POSITIVE):
        raise ValueError("negative basis is not bound to the positive basis")
    states, edges = exact_graph()
    audit_records = None
    if include_audit:
        audit = load_json(AUDIT)
        inputs = audit.get("inputs", {})
        if (
            inputs.get("positive_trace_basis_sha256") != sha256(POSITIVE)
            or inputs.get("negative_trace_basis_sha256") != sha256(NEGATIVE)
        ):
            raise ValueError("replay audit input hashes differ")
        audit_records = audit.get("records")
        if not isinstance(audit_records, dict):
            raise ValueError("replay audit records are absent")
    witnesses = [
        render_witness(
            item,
            kind=kind,
            states=states,
            edges=edges,
            audit_records=audit_records,
        )
        for kind, collection in (
            ("positive", positive.get("positive_traces", [])),
            ("negative", negative.get("negative_traces", [])),
        )
        for item in collection
    ]
    if (
        len(witnesses) != 40
        or len({item["witness_id"] for item in witnesses}) != 40
        or sum(item["kind"] == "positive" for item in witnesses) != 20
    ):
        raise ValueError("expected 20 positive and 20 negative unique traces")
    corpus = {"schema_version": "1.0", "task_id": TASK_ID, "witnesses": witnesses}
    TraceCorpus.model_validate(corpus)
    return corpus


def rendered(*, include_audit: bool) -> bytes:
    return yaml.safe_dump(
        build(include_audit=include_audit), sort_keys=False, width=120
    ).encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--without-audit", action="store_true")
    args = parser.parse_args()
    content = rendered(include_audit=not args.without_audit and AUDIT.is_file())
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != content:
            raise SystemExit(f"stale asyncio trace corpus: {OUTPUT.relative_to(ROOT)}")
    else:
        OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
