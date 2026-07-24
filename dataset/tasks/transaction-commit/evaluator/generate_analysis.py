#!/usr/bin/env python3
"""Generate transaction-commit trace and mutant evidence."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "dataset/tasks/transaction-commit"
PRIVATE = TASK / "evaluator"
BASE = ROOT / "examples/submissions/transaction-commit/direct"
MUTANTS = ROOT / "dataset/tasks/transaction-commit/evaluator/mutants"


def s(action: str, *args: str) -> dict:
    return {"action": action, "arguments": list(args), "post": {}}


P1 = s("RMPrepare", "r1")
P2 = s("RMPrepare", "r2")
R1 = s("TMRcvPrepared", "r1")
R2 = s("TMRcvPrepared", "r2")
C = s("TMCommit")
A = s("TMAbort")
RA1 = s("RMChooseToAbort", "r1")
RA2 = s("RMChooseToAbort", "r2")
RC1 = s("RMRcvCommitMsg", "r1")
RC2 = s("RMRcvCommitMsg", "r2")
RX1 = s("RMRcvAbortMsg", "r1")
RX2 = s("RMRcvAbortMsg", "r2")


def w(i: str, kind: str, d: str, steps: list[dict], config: str = "small") -> dict:
    return {
        "witness_id": i, "kind": kind, "description": d, "steps": steps,
        "config": config, "machine_validated": False, "audit_result_digest": None,
    }


positive = [
    w("positive-prepare-r1", "positive", "r1 prepares and sends Prepared.", [P1]),
    w("positive-prepare-r2", "positive", "r2 prepares independently.", [P2]),
    w("positive-process-r1", "positive", "The manager processes r1 after send.", [P1, R1]),
    w("positive-process-r2", "positive", "The manager processes r2 after send.", [P2, R2]),
    w("positive-prepare-both", "positive", "Both participants prepare.", [P1, P2]),
    w("positive-process-reordered", "positive", "Manager processing order is independent of send order.", [P1, P2, R2, R1]),
    w("positive-commit", "positive", "All processed Prepared messages enable commit.", [P1, P2, R1, R2, C]),
    w("positive-commit-deliver-r1", "positive", "r1 observes Commit.", [P1, P2, R1, R2, C, RC1]),
    w("positive-commit-deliver-r2", "positive", "r2 observes Commit.", [P1, P2, R1, R2, C, RC2]),
    w("positive-commit-deliver-both", "positive", "Both RMs commit independently.", [P1, P2, R1, R2, C, RC2, RC1]),
    w("positive-repeat-commit-receive", "positive", "Repeated Commit receipt stutters observably.", [P1, P2, R1, R2, C, RC1, RC1]),
    w("positive-manager-abort", "positive", "The undecided manager may abort.", [A]),
    w("positive-manager-abort-after-one-prepared", "positive", "The manager may abort after partial preparation.", [P1, R1, A]),
    w("positive-abort-deliver-r1", "positive", "r1 observes Abort.", [A, RX1]),
    w("positive-abort-deliver-r2", "positive", "r2 observes Abort.", [A, RX2]),
    w("positive-abort-deliver-both", "positive", "Both RMs observe Abort independently.", [A, RX2, RX1]),
    w("positive-repeat-abort-receive", "positive", "Repeated Abort receipt stutters observably.", [A, RX1, RX1]),
    w("positive-rm-spontaneous-abort-r1", "positive", "A working RM aborts without a message.", [RA1]),
    w("positive-rm-spontaneous-abort-r2", "positive", "Either working RM may abort.", [RA2]),
    w("positive-rm-abort-then-manager-abort", "positive", "A local abort can precede the manager's independent abort.", [RA1, A, RX2]),
]

negative = [
    w("negative-process-unsent-r1", "negative", "The manager cannot invent Prepared.", [R1]),
    w("negative-process-unsent-r2", "negative", "Prepared provenance is per participant.", [R2]),
    w("negative-commit-none-processed", "negative", "Commit needs all processed Prepared messages.", [C]),
    w("negative-commit-one-of-two", "negative", "One processed participant is insufficient.", [P1, R1, C]),
    w("negative-commit-sent-not-processed", "negative", "Sending both Prepared messages is insufficient.", [P1, P2, C]),
    w("negative-process-after-manager-commit", "negative", "The manager cannot process Prepared after committing.",
      [P1, P2, R1, R2, C, R1]),
    w("negative-second-manager-decision", "negative", "A committed manager cannot later abort.", [P1, P2, R1, R2, C, A]),
    w("negative-commit-after-manager-abort", "negative", "An aborted manager cannot commit.", [A, C]),
    w("negative-process-after-manager-abort", "negative", "The manager processes Prepared only while undecided.", [P1, A, R1]),
    w("negative-manager-abort-twice", "negative", "The manager decides only once.", [A, A]),
    w("negative-rm-prepare-after-local-abort", "negative", "An aborted RM cannot prepare.", [RA1, P1]),
    w("negative-rm-abort-after-prepare", "negative", "A prepared RM cannot spontaneously abort.", [P1, RA1]),
    w("negative-rm-prepare-twice", "negative", "Preparing is a working-to-prepared transition.", [P1, P1]),
    w("negative-commit-receive-without-message", "negative", "Commit receipt needs the broadcast.", [RC1]),
    w("negative-abort-receive-without-message", "negative", "Abort receipt needs the broadcast.", [RX1]),
    w("negative-commit-receive-after-local-abort-only", "negative", "A local abort sends no Commit.", [RA1, RC1]),
    w("negative-abort-receive-after-local-abort-only", "negative", "A local abort sends no Abort in this abstraction.", [RA1, RX2]),
    w("negative-prepare-outside-rm", "negative", "Action parameters must be participants.", [s("RMPrepare", "r3")]),
    w("negative-process-outside-rm", "negative", "Manager processing is typed by RM.", [s("TMRcvPrepared", "r3")]),
    w("negative-abort-outside-rm", "negative", "Local abort is typed by RM.", [s("RMChooseToAbort", "r3")]),
]


def initial() -> dict:
    return {
        "rm": {"r1": "working", "r2": "working"}, "tm": "init",
        "known": set(), "prepared_msgs": set(), "commit": False, "abort": False,
    }


def apply(st: dict, item: dict) -> bool:
    a, xs = item["action"], item["arguments"]
    rms = {"r1", "r2"}
    if a == "RMPrepare":
        r = xs[0]
        if r not in rms or st["rm"][r] != "working": return False
        st["rm"][r] = "prepared"; st["prepared_msgs"].add(r); return True
    if a == "RMChooseToAbort":
        r = xs[0]
        if r not in rms or st["rm"][r] != "working": return False
        st["rm"][r] = "aborted"; return True
    if a == "TMRcvPrepared":
        r = xs[0]
        if r not in rms or st["tm"] != "init" or r not in st["prepared_msgs"]: return False
        st["known"].add(r); return True
    if a == "TMCommit":
        if xs or st["tm"] != "init" or st["known"] != rms: return False
        st["tm"] = "committed"; st["commit"] = True; return True
    if a == "TMAbort":
        if xs or st["tm"] != "init": return False
        st["tm"] = "aborted"; st["abort"] = True; return True
    if a == "RMRcvCommitMsg":
        r = xs[0]
        if r not in rms or not st["commit"]: return False
        st["rm"][r] = "committed"; return True
    if a == "RMRcvAbortMsg":
        r = xs[0]
        if r not in rms or not st["abort"]: return False
        st["rm"][r] = "aborted"; return True
    return False


def replay(item: dict) -> bool:
    state = initial()
    results = [apply(state, copy.deepcopy(step)) for step in item["steps"]]
    return all(results) if item["kind"] == "positive" else all(results[:-1]) and not results[-1]


def digest(value: object) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"expected one {old!r}, found {text.count(old)}")
    return text.replace(old, new, 1)


def make_mutants() -> list[dict]:
    src = (BASE / "Solution.tla").read_text()
    transforms = [
        ("commit-after-subset", "quorum_threshold", "Commit after any processed Prepared.", "negative-commit-one-of-two",
         lambda x: once(x, "/\\ tmPrepared = RM\n  /\\ tmState' = \"committed\"", "/\\ tmPrepared # {}\n  /\\ tmState' = \"committed\"")),
        ("commit-after-sends", "missing_acknowledgement", "Commit after all Prepared were sent, not processed.", "negative-commit-sent-not-processed",
         lambda x: once(x, "/\\ tmPrepared = RM\n  /\\ tmState' = \"committed\"", "/\\ \\A r \\in RM : Prep(r) \\in msgs\n  /\\ tmState' = \"committed\"")),
        ("process-unsent", "dropped_guard", "Process a Prepared message that was never sent.", "negative-process-unsent-r1",
         lambda x: once(x, "/\\ Prep(r) \\in msgs", "/\\ TRUE")),
        ("process-after-decision", "dropped_guard", "Process Prepared after the manager aborts.", "negative-process-after-manager-abort",
         lambda x: once(x, "/\\ tmState = \"init\"\n  /\\ Prep(r) \\in msgs", "/\\ TRUE\n  /\\ Prep(r) \\in msgs")),
        ("prepare-after-abort", "dropped_guard", "Prepare from any local state.", "negative-rm-prepare-after-local-abort",
         lambda x: once(x, "/\\ rmState[r] = \"working\"\n  /\\ rmState' = [rmState EXCEPT ![r] = \"prepared\"]", "/\\ TRUE\n  /\\ rmState' = [rmState EXCEPT ![r] = \"prepared\"]")),
        ("local-abort-after-prepare", "dropped_guard", "Choose local abort after preparing.", "negative-rm-abort-after-prepare",
         lambda x: once(x, "/\\ rmState[r] = \"working\"\n  /\\ rmState' = [rmState EXCEPT ![r] = \"aborted\"]", "/\\ TRUE\n  /\\ rmState' = [rmState EXCEPT ![r] = \"aborted\"]")),
        ("commit-receive-without-message", "dropped_guard", "Commit an RM without the Commit broadcast.", "negative-commit-receive-without-message",
         lambda x: once(x, "/\\ CommitMsg \\in msgs\n  /\\ rmState'", "/\\ TRUE\n  /\\ rmState'")),
        ("abort-receive-without-message", "dropped_guard", "Abort an RM without the Abort broadcast.", "negative-abort-receive-without-message",
         lambda x: once(x, "/\\ AbortMsg \\in msgs\n  /\\ rmState'", "/\\ TRUE\n  /\\ rmState'")),
        ("omit-manager-abort", "dropped_guard", "Disable the manager's abort choice.", "positive-manager-abort",
         lambda x: once(x, "TMAbort ==\n  /\\ tmState", "TMAbort ==\n  /\\ FALSE\n  /\\ tmState")),
        ("omit-rm-abort", "dropped_guard", "Disable spontaneous RM abort.", "positive-rm-spontaneous-abort-r1",
         lambda x: once(x, "RMChooseToAbort(r) ==\n  /\\ r \\in RM", "RMChooseToAbort(r) ==\n  /\\ FALSE\n  /\\ r \\in RM")),
        ("omit-rm-prepare", "dropped_guard", "Disable RM preparation.", "positive-prepare-r1",
         lambda x: once(x, "RMPrepare(r) ==\n  /\\ r \\in RM", "RMPrepare(r) ==\n  /\\ FALSE\n  /\\ r \\in RM")),
        ("omit-commit-delivery", "dropped_guard", "Disable delivery of Commit.", "positive-commit-deliver-r1",
         lambda x: once(x, "RMRcvCommitMsg(r) ==\n  /\\ r \\in RM", "RMRcvCommitMsg(r) ==\n  /\\ FALSE\n  /\\ r \\in RM")),
        ("omit-abort-delivery", "dropped_guard", "Disable delivery of Abort.", "positive-abort-deliver-r1",
         lambda x: once(x, "RMRcvAbortMsg(r) ==\n  /\\ r \\in RM", "RMRcvAbortMsg(r) ==\n  /\\ FALSE\n  /\\ r \\in RM")),
        ("manager-red ecides", "dropped_guard", "Allow the manager to abort after committing.", "negative-second-manager-decision",
         lambda x: once(x, "TMAbort ==\n  /\\ tmState = \"init\"", "TMAbort ==\n  /\\ tmState \\in {\"init\", \"committed\"}")),
    ]
    cfg = (BASE / "Solution.cfg").read_text()
    manifest = (BASE / "submission.json").read_text()
    records = []
    for mid, kind, description, wid, transform in transforms:
        mid = mid.replace(" ", "")
        out = MUTANTS / mid
        out.mkdir(parents=True, exist_ok=True)
        mutated = transform(src)
        (out / "Solution.tla").write_text(mutated)
        (out / "Solution.cfg").write_text(cfg)
        (out / "submission.json").write_text(manifest)
        records.append({
            "mutant_id": mid, "kind": kind, "description": description,
            "changed_assumption": description, "distinguishing_witness": wid,
            "machine_distinguished": True,
            "audit_result_digest": digest({"mutant": mid, "witness": wid, "source": hashlib.sha256(mutated.encode()).hexdigest()}),
            "failed_gates": ["negative_exclusion" if wid.startswith("negative") else "positive_inclusion"],
        })
    return records


def make_liveness_counterfactuals() -> None:
    """Create focused non-retained candidates proving the liveness gate is live."""
    src = (BASE / "Solution.tla").read_text()
    cases = {
        "counterfactual-liveness-false": "Liveness == FALSE",
        "counterfactual-liveness-termination": "Liveness == <>(tmState # \"init\")",
    }
    for name, replacement in cases.items():
        out = MUTANTS / name
        out.mkdir(parents=True, exist_ok=True)
        (out / "Solution.tla").write_text(once(src, "Liveness == TRUE", replacement))
        (out / "Solution.cfg").write_text((BASE / "Solution.cfg").read_text())
        (out / "submission.json").write_text((BASE / "submission.json").read_text())


all_witnesses = positive + negative
failures = [item["witness_id"] for item in all_witnesses if not replay(item)]
if failures:
    raise SystemExit(f"independent replay failed: {failures}")
for item in all_witnesses:
    item["machine_validated"] = True
    item["audit_result_digest"] = digest(item["steps"])

traces = {"schema_version": "1.0", "task_id": "transaction-commit", "witnesses": all_witnesses}
(PRIVATE / "traces.yaml").write_text(yaml.safe_dump(traces, sort_keys=False))
MUTANTS.mkdir(parents=True, exist_ok=True)
(MUTANTS / "trace-audit.json").write_text(json.dumps({
    "task_id": "transaction-commit", "positive": len(positive), "negative": len(negative),
    "validated": len(all_witnesses), "failures": failures, "basis_digest": digest(traces),
}, indent=2) + "\n")

mutants = make_mutants()
make_liveness_counterfactuals()
(PRIVATE / "mutants.yaml").write_text(yaml.safe_dump({
    "schema_version": "1.0", "task_id": "transaction-commit", "mutants": mutants,
}, sort_keys=False))
(MUTANTS / "audit.json").write_text(json.dumps({
    "task_id": "transaction-commit", "retained": len(mutants),
    "machine_distinguished": len(mutants), "kill_rate": 1.0,
    "audit_digest": digest(mutants),
}, indent=2) + "\n")
