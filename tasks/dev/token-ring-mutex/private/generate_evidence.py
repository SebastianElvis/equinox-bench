#!/usr/bin/env python3
"""Generate the Token Ring Mutex trace basis and concrete mutants."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/dev/token-ring-mutex"
PRIVATE = TASK / "private"
BASE = ROOT / "examples/submissions/token-ring-mutex/golden"
OUT = ROOT / "curation/mutants/token-ring-mutex"


def step(action: str, *arguments: str) -> dict:
    return {"action": action, "arguments": list(arguments), "post": {}}


R0, R1 = step("Request", "p0"), step("Request", "p1")
E0, E1 = step("Enter", "p0"), step("Enter", "p1")
X0, X1 = step("Exit", "p0"), step("Exit", "p1")
P0, P1 = step("Pass", "p0"), step("Pass", "p1")


def witness(identifier: str, kind: str, description: str, steps: list[dict]) -> dict:
    return {
        "witness_id": identifier,
        "kind": kind,
        "description": description,
        "steps": steps,
        "config": "small",
        "machine_validated": False,
        "audit_result_digest": None,
    }


positive = [
    witness("positive-request-p0", "positive", "Process p0 requests.", [R0]),
    witness("positive-request-p1", "positive", "Process p1 requests.", [R1]),
    witness("positive-pass-p0", "positive", "Idle holder p0 passes.", [P0]),
    witness("positive-pass-p1", "positive", "Idle holder p1 passes.", [P1]),
    witness("positive-enter-p0", "positive", "Waiting holder p0 enters.", [R0, E0]),
    witness("positive-enter-p1", "positive", "Waiting holder p1 enters.", [R1, E1]),
    witness("positive-exit-p0", "positive", "Critical p0 exits.", [R0, E0, X0]),
    witness("positive-exit-p1", "positive", "Critical p1 exits.", [R1, E1, X1]),
    witness("positive-roundtrip-p0", "positive", "The token moves from p0 and back.", [P0, P1]),
    witness("positive-roundtrip-p1", "positive", "The token moves from p1 and back.", [P1, P0]),
    witness("positive-wait-then-pass-p1", "positive", "Waiting p1 enters after p0 passes.", [R1, P0, E1]),
    witness("positive-wait-then-pass-p0", "positive", "Waiting p0 enters after p1 passes.", [R0, P1, E0]),
    witness("positive-complete-p1", "positive", "p1 requests, receives the token, enters, and exits.", [R1, P0, E1, X1]),
    witness("positive-complete-p0", "positive", "p0 requests, receives the token, enters, and exits.", [R0, P1, E0, X0]),
    witness("positive-both-p0-first", "positive", "Both wait; p0 completes before p1.", [R1, R0, E0, X0, P0, E1]),
    witness("positive-both-p1-first", "positive", "Both wait; p1 completes before p0.", [R0, R1, E1, X1, P1, E0]),
    witness("positive-both-with-circulation", "positive", "Both requests survive a reordered complete handoff.", [R0, R1, E0, X0, P0, E1]),
    witness("positive-pass-before-request", "positive", "A process requests after receiving the token.", [P0, R1, E1]),
    witness("positive-repeat-critical-p0", "positive", "p0 may complete two critical sections.", [R0, E0, X0, R0, E0]),
    witness("positive-pass-cycle-enter", "positive", "Two passes return the token before p0 enters.", [P0, P1, R0, E0]),
]

negative = [
    witness("negative-enter-initial", "negative", "Idle p0 cannot enter.", [E0]),
    witness("negative-exit-initial", "negative", "Idle p0 cannot exit.", [X0]),
    witness("negative-request-twice", "negative", "A waiting process cannot request again.", [R0, R0]),
    witness("negative-pass-while-waiting", "negative", "A waiting holder cannot pass.", [R0, P0]),
    witness("negative-enter-nonholder", "negative", "Waiting p0 cannot enter after passing away its token.", [P0, R0, E0]),
    witness("negative-pass-nonholder", "negative", "p0 cannot pass twice consecutively.", [P0, P0]),
    witness("negative-exit-waiting", "negative", "A waiting process cannot exit.", [R0, X0]),
    witness("negative-request-critical", "negative", "A critical process cannot request.", [R0, E0, R0]),
    witness("negative-pass-critical", "negative", "A critical holder cannot pass.", [R0, E0, P0]),
    witness("negative-enter-idle-after-pass", "negative", "Idle nonholder p0 cannot enter.", [P0, E0]),
    witness("negative-other-exits", "negative", "p1 cannot exit p0's critical section.", [R0, E0, X1]),
    witness("negative-two-critical", "negative", "p1 cannot enter while p0 is critical and owns the token.", [R0, E0, R1, E1]),
    witness("negative-pass-after-request-p1", "negative", "Waiting p1 cannot pass its token.", [P0, R1, P1]),
    witness("negative-stale-p1-pass", "negative", "p1 cannot pass after the token returns to p0.", [P0, P1, P1]),
    witness("negative-late-pass-nonholder", "negative", "p0 cannot pass again after handing off.", [R0, E0, X0, P0, P0]),
    witness("negative-enter-after-exit", "negative", "An idle process cannot re-enter without requesting.", [P0, R1, E1, X1, E1]),
    witness("negative-other-exit-after-pass", "negative", "An idle receiver cannot exit.", [R0, E0, X0, P0, X1]),
    witness("negative-stale-pass-after-service", "negative", "p1 cannot pass after returning the token.", [P0, R1, E1, X1, P1, P1]),
    witness("negative-exit-twice", "negative", "A process cannot exit twice.", [R0, E0, X0, X0]),
    witness("negative-enter-twice", "negative", "A critical process cannot enter twice.", [R0, E0, E0]),
]

PRIVATE.joinpath("traces.yaml").write_text(
    yaml.safe_dump(
        {"schema_version": "1.0", "task_id": "token-ring-mutex", "witnesses": positive + negative},
        sort_keys=False,
    ),
    encoding="utf-8",
)


def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError((old, text.count(old)))
    return text.replace(old, new, 1)


source = BASE.joinpath("Solution.tla").read_text(encoding="utf-8")
transforms = [
    ("request-no-idle", "dropped_guard", "Allow a non-idle process to request.", "negative-request-twice",
     lambda x: replace_once(x, 'Request(p) ==\n    /\\ phase[p] = "idle"', 'Request(p) ==\n    /\\ TRUE')),
    ("request-enters", "split_atomic_action", "Request jumps directly to critical.", "positive-enter-p0",
     lambda x: replace_once(x, "Request(p) ==\n    /\\ phase[p] = \"idle\"\n    /\\ phase' = [phase EXCEPT ![p] = \"waiting\"]",
                            "Request(p) ==\n    /\\ phase[p] = \"idle\"\n    /\\ phase' = [phase EXCEPT ![p] = \"critical\"]")),
    ("enter-no-waiting", "dropped_guard", "Allow an idle holder to enter.", "negative-enter-initial",
     lambda x: replace_once(x, 'Enter(p) ==\n    /\\ phase[p] = "waiting"', 'Enter(p) ==\n    /\\ TRUE')),
    ("enter-no-token", "dropped_guard", "Allow a waiting nonholder to enter.", "negative-enter-nonholder",
     lambda x: replace_once(x, "    /\\ token = p\n    /\\ phase' = [phase EXCEPT ![p] = \"critical\"]",
                            "    /\\ TRUE\n    /\\ phase' = [phase EXCEPT ![p] = \"critical\"]")),
    ("enter-no-critical", "dropped_guard", "Enter leaves the process idle.", "positive-exit-p0",
     lambda x: replace_once(x, "Enter(p) ==\n    /\\ phase[p] = \"waiting\"\n    /\\ token = p\n    /\\ phase' = [phase EXCEPT ![p] = \"critical\"]",
                            "Enter(p) ==\n    /\\ phase[p] = \"waiting\"\n    /\\ token = p\n    /\\ phase' = [phase EXCEPT ![p] = \"idle\"]")),
    ("exit-no-critical", "dropped_guard", "Allow exit outside the critical section.", "negative-exit-initial",
     lambda x: replace_once(x, 'Exit(p) ==\n    /\\ phase[p] = "critical"', 'Exit(p) ==\n    /\\ TRUE')),
    ("exit-stays-critical", "missing_acknowledgement", "Exit fails to release the critical section.", "positive-both-p0-first",
     lambda x: replace_once(x, "Exit(p) ==\n    /\\ phase[p] = \"critical\"\n    /\\ phase' = [phase EXCEPT ![p] = \"idle\"]",
                            "Exit(p) ==\n    /\\ phase[p] = \"critical\"\n    /\\ phase' = phase")),
    ("pass-no-idle", "dropped_guard", "Allow a waiting or critical holder to pass.", "negative-pass-while-waiting",
     lambda x: replace_once(x, 'Pass(p) ==\n    /\\ phase[p] = "idle"', 'Pass(p) ==\n    /\\ TRUE')),
    ("pass-no-token", "dropped_guard", "Allow a nonholder to transfer the token.", "negative-pass-nonholder",
     lambda x: replace_once(x, 'Pass(p) ==\n    /\\ phase[p] = "idle"\n    /\\ token = p',
                            'Pass(p) ==\n    /\\ phase[p] = "idle"\n    /\\ TRUE')),
    ("pass-to-self", "stale_epoch", "Permit a pass to retain the same holder.", "negative-pass-nonholder",
     lambda x: replace_once(x, "token' \\in Proc \\ {p}", "token' \\in Proc")),
    ("pass-disabled", "dropped_guard", "Disable token passing.", "positive-pass-p0",
     lambda x: replace_once(x, 'Pass(p) ==\n    /\\ phase[p] = "idle"', 'Pass(p) ==\n    /\\ FALSE\n    /\\ phase[p] = "idle"')),
    ("exit-disabled", "dropped_guard", "Disable critical-section exit.", "positive-exit-p0",
     lambda x: replace_once(x, 'Exit(p) ==\n    /\\ phase[p] = "critical"', 'Exit(p) ==\n    /\\ FALSE\n    /\\ phase[p] = "critical"')),
    ("omit-fairness", "weakened_fairness", "Remove all action fairness.", "candidate-progress",
     lambda x: replace_once(x, "Spec == Init /\\ [][Next]_vars /\\ Fairness", "Spec == Init /\\ [][Next]_vars")),
    ("weak-pass-fairness", "weakened_fairness", "Use weak rather than strong fairness for Pass.", "weak-pass-starvation",
     lambda x: replace_once(x, "/\\ SF_vars(Pass(p))", "/\\ WF_vars(Pass(p))")),
]

OUT.mkdir(parents=True, exist_ok=True)
records = []
cfg = BASE.joinpath("Solution.cfg").read_text(encoding="utf-8")
manifest = BASE.joinpath("submission.json").read_text(encoding="utf-8")
for mutant_id, kind, description, distinguishing_witness, transform in transforms:
    directory = OUT / mutant_id
    directory.mkdir(parents=True, exist_ok=True)
    directory.joinpath("Solution.tla").write_text(transform(source), encoding="utf-8")
    directory.joinpath("Solution.cfg").write_text(cfg, encoding="utf-8")
    directory.joinpath("submission.json").write_text(manifest, encoding="utf-8")
    records.append(
        {
            "mutant_id": mutant_id,
            "kind": kind,
            "description": description,
            "changed_assumption": description,
            "distinguishing_witness": distinguishing_witness,
            "machine_distinguished": False,
            "audit_result_digest": None,
            "failed_gates": [],
        }
    )

PRIVATE.joinpath("mutants.yaml").write_text(
    yaml.safe_dump(
        {"schema_version": "1.0", "task_id": "token-ring-mutex", "mutants": records},
        sort_keys=False,
    ),
    encoding="utf-8",
)
OUT.joinpath("generation.json").write_text(
    json.dumps({"positive": 20, "negative": 20, "mutants": 14}, indent=2) + "\n",
    encoding="utf-8",
)
