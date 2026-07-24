#!/usr/bin/env python3
"""Generate the curated trace basis and retained FIFO readers-writers mutants."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "dataset/tasks/readers-writers-fifo"
GOLDEN = ROOT / "examples/submissions/readers-writers-fifo/golden"
MUTANTS = ROOT / "dataset/tasks/readers-writers-fifo/evaluator/mutants"


def step(action: str, *arguments: str, post: dict[str, str] | None = None) -> dict:
    return {"action": action, "arguments": list(arguments), "post": post or {}}


RR0 = step("RequestRead", "a0")
RR1 = step("RequestRead", "a1")
RW0 = step("RequestWrite", "a0")
RW1 = step("RequestWrite", "a1")
ADMIT = step("Admit")
F0 = step("Finish", "a0")
F1 = step("Finish", "a1")


POSITIVE = [
    ("positive-request-read-a0", "Actor a0 queues a read.", [RR0], "small"),
    ("positive-request-read-a1", "Actor a1 queues a read.", [RR1], "small"),
    ("positive-request-write-a0", "Actor a0 queues a write.", [RW0], "small"),
    ("positive-request-write-a1", "Actor a1 queues a write.", [RW1], "small"),
    ("positive-admit-reader-a0", "The head reader is admitted.", [RR0, ADMIT], "small"),
    ("positive-admit-writer-a0", "The head writer is admitted exclusively.", [RW0, ADMIT], "small"),
    ("positive-reader-cycle-a0", "A reader is admitted and finishes.", [RR0, ADMIT, F0], "small"),
    ("positive-writer-cycle-a0", "A writer is admitted and finishes.", [RW0, ADMIT, F0], "small"),
    ("positive-two-read-requests", "Two readers queue in FIFO order.", [RR0, RR1], "small"),
    ("positive-first-of-two-readers", "The first queued reader is admitted.", [RR0, RR1, ADMIT], "small"),
    ("positive-concurrent-readers", "Both queued readers are admitted.", [RR0, RR1, ADMIT, ADMIT], "small"),
    ("positive-one-reader-remains", "One of two active readers finishes.", [RR0, RR1, ADMIT, ADMIT, F0], "small"),
    ("positive-both-readers-finish", "Both active readers finish.", [RR0, RR1, ADMIT, ADMIT, F0, F1], "small"),
    ("positive-reader-before-writer", "A writer queues behind an active reader.", [RR0, ADMIT, RW1], "small"),
    ("positive-reader-then-writer", "The writer enters after the reader finishes.", [RR0, ADMIT, RW1, F0, ADMIT], "small"),
    ("positive-writer-before-reader", "A reader queues behind an active writer.", [RW0, ADMIT, RR1], "small"),
    ("positive-writer-then-reader", "The reader enters after the writer finishes.", [RW0, ADMIT, RR1, F0, ADMIT], "small"),
    ("positive-write-read-queue-order", "A read remains behind an earlier write.", [RW0, RR1], "small"),
    ("positive-read-write-queue-order", "A write remains behind an earlier read.", [RR0, RW1], "small"),
    ("positive-same-actor-both-modes", "One actor may queue one request of each mode.", [RR0, RW0], "small"),
    ("positive-active-reader-requeues", "An admitted reader may enqueue its next read.", [RR0, ADMIT, RR0], "small"),
    ("positive-singleton-alternation", "The singleton scope completes read then write.", [RR0, ADMIT, F0, RW0, ADMIT, F0], "edge"),
]


NEGATIVE = [
    ("negative-duplicate-read-request", "A duplicate queued read is rejected.", [RR0, RR0], "small"),
    ("negative-duplicate-write-request", "A duplicate queued write is rejected.", [RW0, RW0], "small"),
    ("negative-admit-empty", "Admission cannot occur with an empty queue.", [ADMIT], "small"),
    ("negative-finish-inactive", "An inactive actor cannot finish.", [F0], "small"),
    ("negative-request-read-outsider", "An actor outside Actor cannot request a read.", [step("RequestRead", "x0")], "small"),
    ("negative-request-write-outsider", "An actor outside Actor cannot request a write.", [step("RequestWrite", "x0")], "small"),
    ("negative-writer-with-reader", "A writer cannot enter while a reader is active.", [RR0, ADMIT, RW1, ADMIT], "small"),
    ("negative-reader-with-writer", "A reader cannot enter while a writer is active.", [RW0, ADMIT, RR1, ADMIT], "small"),
    ("negative-bypass-write-head", "A read behind a write cannot be admitted first.", [RW0, RR1, step("Admit", post={"readers": "{a1}", "writers": "{}", "waiting": "<< <<\"read\", a1>> >>"})], "small"),
    ("negative-bypass-blocked-write", "A read cannot bypass a blocked write head.", [RR0, ADMIT, RW1, RR0, ADMIT], "small"),
    ("negative-finish-clears-peer", "Finishing one reader cannot clear another.", [RR0, RR1, ADMIT, ADMIT, step("Finish", "a0", post={"readers": "{}"})], "small"),
    ("negative-finish-changes-queue", "Finish leaves the waiting queue unchanged.", [RW0, ADMIT, step("Finish", "a0", post={"waiting": "<< <<\"read\", a1>> >>"})], "small"),
    ("negative-read-request-activates", "A read request cannot directly activate its actor.", [step("RequestRead", "a0", post={"readers": "{a0}"})], "small"),
    ("negative-write-request-activates", "A write request cannot directly activate its actor.", [step("RequestWrite", "a0", post={"writers": "{a0}"})], "small"),
    ("negative-read-admitted-as-writer", "A read head cannot create a writer.", [RR0, step("Admit", post={"writers": "{a0}"})], "small"),
    ("negative-write-admitted-as-reader", "A write head cannot create a reader.", [RW0, step("Admit", post={"readers": "{a0}"})], "small"),
    ("negative-write-before-reader-finishes", "A queued writer remains blocked until all readers finish.", [RR0, RR1, ADMIT, ADMIT, RW0, F0, ADMIT], "small"),
    ("negative-read-request-wrong-actor", "RequestRead appends the requesting actor.", [step("RequestRead", "a0", post={"waiting": "<< <<\"read\", a1>> >>"})], "small"),
    ("negative-write-request-wrong-mode", "RequestWrite appends write mode.", [step("RequestWrite", "a0", post={"waiting": "<< <<\"read\", a0>> >>"})], "small"),
    ("negative-admit-keeps-head", "Admission must dequeue the head.", [RR0, step("Admit", post={"waiting": "waiting"})], "small"),
    ("negative-read-request-prepends", "A later read cannot jump ahead of a write.", [RW0, step("RequestRead", "a1", post={"waiting": "<< <<\"read\", a1>>, <<\"write\", a0>> >>"})], "small"),
    ("negative-write-request-prepends", "A later write cannot jump ahead of a read.", [RR0, step("RequestWrite", "a1", post={"waiting": "<< <<\"write\", a1>>, <<\"read\", a0>> >>"})], "small"),
]


MUTANT_SPECS = [
    ("duplicate-read-request", "replace queued-read uniqueness with a two-request queue bound", "negative-duplicate-read-request", [('    /\\ a \\notin Queued("read")', "    /\\ Len(waiting) < 2")]),
    ("duplicate-write-request", "replace queued-write uniqueness with a two-request queue bound", "negative-duplicate-write-request", [('    /\\ a \\notin Queued("write")', "    /\\ Len(waiting) < 2")]),
    ("admit-tail", "inspect the tail request rather than the FIFO head", "negative-bypass-write-head", [("Head(waiting)", "waiting[Len(waiting)]")]),
    ("writer-with-readers", "allow a write head while readers remain active", "negative-writer-with-reader", [('                ELSE /\\ readers = {}', "                ELSE /\\ TRUE")]),
    ("admit-with-writer", "allow admission while a writer is active", "negative-reader-with-writer", [('    /\\ waiting # <<>> /\\ writers = {}', "    /\\ waiting # <<>>")]),
    ("finish-inactive", "allow inactive actors to finish", "negative-finish-inactive", [('    /\\ a \\in readers \\cup writers', "    /\\ a \\in Actor")]),
    ("finish-clears-readers", "finishing one reader clears every reader", "negative-finish-clears-peer", [("readers' = readers \\ {a}", "readers' = {}")]),
    ("read-request-prepends", "prepend read requests instead of appending", "negative-read-request-prepends", [('Append(waiting, <<"read", a>>)', '<<<<"read", a>>>> \\o waiting')]),
    ("write-request-prepends", "prepend write requests instead of appending", "negative-write-request-prepends", [('Append(waiting, <<"write", a>>)', '<<<<"write", a>>>> \\o waiting')]),
    ("admit-no-dequeue", "leave the admitted request at the queue head", "negative-admit-keeps-head", [("    /\\ waiting' = Tail(waiting)", "    /\\ waiting' = waiting")]),
    ("serialize-readers", "require no active reader before admitting another reader", "positive-concurrent-readers", [('          /\\ IF mode = "read"', '          /\\ (mode = "read" => readers = {})\n          /\\ IF mode = "read"')]),
    ("omit-admit-fairness", "omit weak fairness for admission", "positive-admit-reader-a0", [("    /\\ WF_vars(Admit)", "/\\ TRUE")]),
]


def trace_corpus() -> dict:
    audit_path = MUTANTS / "trace-audit-final.json"
    audit_records = {}
    if audit_path.exists():
        audit_records = json.loads(audit_path.read_text()).get("records", {})
    witnesses = []
    for kind, records in (("positive", POSITIVE), ("negative", NEGATIVE)):
        for witness_id, description, steps, config in records:
            record = audit_records.get(witness_id)
            witness = {
                    "witness_id": witness_id,
                    "kind": kind,
                    "description": description,
                    "steps": steps,
                    "config": config,
                    "machine_validated": bool(record and record.get("validated")),
                }
            if record and record.get("validated"):
                witness["audit_result_digest"] = record["result_digest"]
            witnesses.append(witness)
    return {"schema_version": "1.0", "task_id": "readers-writers-fifo", "witnesses": witnesses}


def generate_mutants() -> None:
    MUTANTS.mkdir(parents=True, exist_ok=True)
    golden_text = (GOLDEN / "Solution.tla").read_text()
    manifest = json.loads((GOLDEN / "submission.json").read_text())
    cfg = (GOLDEN / "Solution.cfg").read_text()
    records = []
    kinds = {
        "duplicate-read-request": "duplicate_message",
        "duplicate-write-request": "duplicate_message",
        "admit-tail": "reordered_message",
        "writer-with-readers": "dropped_guard",
        "admit-with-writer": "dropped_guard",
        "finish-inactive": "dropped_guard",
        "finish-clears-readers": "split_atomic_action",
        "read-request-prepends": "reordered_message",
        "write-request-prepends": "reordered_message",
        "admit-no-dequeue": "duplicate_message",
        "serialize-readers": "missing_acknowledgement",
        "omit-admit-fairness": "weakened_fairness",
    }
    for mutant_id, description, witness, replacements in MUTANT_SPECS:
        text = golden_text
        for old, new in replacements:
            if old not in text:
                raise RuntimeError(f"{mutant_id}: replacement anchor not found: {old!r}")
            text = text.replace(old, new, 1)
        target = MUTANTS / mutant_id
        target.mkdir(parents=True, exist_ok=True)
        (target / "Solution.tla").write_text(text)
        (target / "Solution.cfg").write_text(cfg)
        (target / "submission.json").write_text(json.dumps(manifest, indent=2) + "\n")
        records.append(
            {
                "mutant_id": mutant_id,
                "kind": kinds[mutant_id],
                "description": description,
                "changed_assumption": description,
                "distinguishing_witness": witness,
                "machine_distinguished": False,
            }
        )
    (TASK / "evaluator/mutants.yaml").write_text(
        yaml.safe_dump(
            {"schema_version": "1.0", "task_id": "readers-writers-fifo", "mutants": records},
            sort_keys=False,
        )
    )


def main() -> None:
    (TASK / "evaluator/traces.yaml").write_text(
        yaml.safe_dump(trace_corpus(), sort_keys=False, width=100)
    )
    generate_mutants()


if __name__ == "__main__":
    main()
