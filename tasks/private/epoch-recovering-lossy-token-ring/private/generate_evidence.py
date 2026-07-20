#!/usr/bin/env python3
"""Generate witnesses, concrete mutants, and the direct golden submission."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/private/epoch-recovering-lossy-token-ring"
PRIVATE = TASK / "private"
ORACLE = PRIVATE / "oracle"
GOLDEN = ROOT / "examples/submissions/epoch-recovering-lossy-token-ring/oracle"
OUT = ROOT / "curation/mutants/epoch-recovering-lossy-token-ring"


def step(action: str, *arguments: int) -> dict:
    return {"action": action, "arguments": [str(argument) for argument in arguments], "post": {}}


R0, R1 = step("Request", 0), step("Request", 1)
E0, E1 = step("Enter", 0), step("Enter", 1)
X0, X1 = step("Exit", 0), step("Exit", 1)
S0, S1 = step("Send", 0), step("Send", 1)
D0, D1 = step("Deliver", 0), step("Deliver", 1)
L0, L1 = step("Drop", 0), step("Drop", 1)
T = step("TickTimeout")
G2 = step("Regenerate", 2)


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
    witness("positive-request-coord", "positive", "Coordinator requests.", [R0]),
    witness("positive-request-peer", "positive", "Peer requests.", [R1]),
    witness("positive-enter-coord", "positive", "Initial holder enters.", [R0, E0]),
    witness("positive-exit-coord", "positive", "Initial holder exits.", [R0, E0, X0]),
    witness("positive-send", "positive", "Idle holder sends clockwise.", [S0]),
    witness("positive-deliver", "positive", "A sent token is delivered.", [S0, D1]),
    witness("positive-peer-enters", "positive", "Waiting successor receives and enters.", [R1, S0, D1, E1]),
    witness("positive-peer-exits", "positive", "Successor completes its critical section.", [R1, S0, D1, E1, X1]),
    witness("positive-roundtrip", "positive", "The token completes one ring circuit.", [S0, D1, S1, D0]),
    witness("positive-drop", "positive", "A pre-final token message is lost.", [S0, L1]),
    witness("positive-timeout", "positive", "The detector advances after loss.", [S0, L1, T]),
    witness("positive-regenerate", "positive", "Coordinator regenerates the next epoch.", [S0, L1, T, G2]),
    witness("positive-final-delivery", "positive", "A final-epoch token is delivered.", [S0, L1, T, G2, S0, D1]),
    witness("positive-final-peer-service", "positive", "Peer enters under recovered epoch.", [R1, S0, L1, T, G2, S0, D1, E1]),
    witness("positive-request-survives-loss", "positive", "A request remains pending through recovery.", [R1, S0, L1, T, G2]),
    witness("positive-coord-after-roundtrip", "positive", "Coordinator enters after a complete circuit.", [S0, D1, S1, D0, R0, E0]),
    witness("positive-two-services", "positive", "Both processes are served in order.", [R0, E0, X0, S0, D1, R1, E1]),
    witness("positive-loss-after-request", "positive", "Holder requests and exits before a later loss.", [R0, E0, X0, S0, L1]),
    witness("positive-final-circuit", "positive", "Recovered token completes a circuit.", [S0, L1, T, G2, S0, D1, S1, D0]),
    witness("positive-recovered-coord-service", "positive", "Coordinator enters immediately after regeneration.", [S0, L1, T, G2, R0, E0]),
]

negative = [
    witness("negative-enter-peer-initial", "negative", "A nonholder cannot enter.", [R1, E1]),
    witness("negative-exit-idle", "negative", "An idle process cannot exit.", [X0]),
    witness("negative-request-twice", "negative", "A waiting process cannot request twice.", [R0, R0]),
    witness("negative-send-waiting", "negative", "A waiting holder cannot send.", [R0, S0]),
    witness("negative-send-critical", "negative", "A critical holder cannot send.", [R0, E0, S0]),
    witness("negative-send-nonholder", "negative", "A nonholder cannot send.", [S0, S0]),
    witness("negative-deliver-without-message", "negative", "Delivery needs an addressed message.", [D1]),
    witness("negative-deliver-wrong-destination", "negative", "Only the addressed successor can receive.", [S0, D0]),
    witness("negative-drop-without-message", "negative", "Loss needs an in-flight token.", [L1]),
    witness("negative-drop-wrong-destination", "negative", "Only the addressed message can be lost.", [S0, L0]),
    witness("negative-timeout-with-holder", "negative", "Detector cannot advance while token held.", [T]),
    witness("negative-timeout-inflight", "negative", "Detector cannot advance while token is in flight.", [S0, T]),
    witness("negative-regenerate-before-timeout", "negative", "Recovery cannot occur immediately after loss.", [S0, L1, G2]),
    witness("negative-regenerate-with-token", "negative", "Recovery cannot duplicate a held token.", [G2]),
    witness("negative-regenerate-wrong-epoch", "negative", "Recovery must use the exact next epoch.", [S0, L1, T, step("Regenerate", 1)]),
    witness("negative-drop-final", "negative", "The final epoch is loss-free.", [S0, L1, T, G2, S0, L1]),
    witness("negative-enter-after-send", "negative", "A sender no longer holds the token.", [R0, S0, E0]),
    witness("negative-enter-before-delivery", "negative", "A waiting destination cannot enter while message is in flight.", [R1, S0, E1]),
    witness("negative-exit-waiting", "negative", "A waiting process cannot exit.", [R1, X1]),
    witness("negative-deliver-twice", "negative", "Delivery does not duplicate a token.", [S0, D1, D1]),
]


def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError((old, text.count(old)))
    return text.replace(old, new, 1)


source = ORACLE.joinpath("Solution.tla").read_text(encoding="utf-8")
transforms = [
    ("request-no-idle", "dropped_guard", "Allow repeated requests.", "negative-request-twice",
     lambda x: replace_once(x, "/\\ phase[p] = \"idle\"\n    /\\ phase' = [phase EXCEPT ![p] = \"waiting\"]",
                            "/\\ TRUE\n    /\\ phase' = [phase EXCEPT ![p] = \"waiting\"]")),
    ("enter-no-holder", "dropped_guard", "Allow a waiting nonholder to enter.", "negative-enter-peer-initial",
     lambda x: replace_once(x, '    /\\ holder = p\n    /\\ seenEpoch[p] = epoch',
                            '    /\\ TRUE\n    /\\ seenEpoch[p] <= epoch')),
    ("exit-no-critical", "dropped_guard", "Allow exit outside critical.", "negative-exit-idle",
     lambda x: replace_once(x, 'Exit(p) ==\n    /\\ p \\in Proc\n    /\\ phase[p] = "critical"',
                            'Exit(p) ==\n    /\\ p \\in Proc\n    /\\ TRUE')),
    ("send-no-idle", "dropped_guard", "Allow a waiting or critical holder to send.", "negative-send-waiting",
     lambda x: replace_once(x, 'Send(p) ==\n    /\\ p \\in Proc\n    /\\ phase[p] = "idle"',
                            'Send(p) ==\n    /\\ p \\in Proc\n    /\\ TRUE')),
    ("send-no-holder", "dropped_guard", "Allow a nonholder to send.", "negative-send-nonholder",
     lambda x: replace_once(x, "    /\\ holder = p\n    /\\ holder' = NoProc",
                            "    /\\ TRUE\n    /\\ holder' = NoProc")),
    ("send-to-self", "reordered_message", "Address a send back to its sender.", "positive-deliver",
     lambda x: replace_once(x, "    /\\ inFlight' = Succ(p)", "    /\\ inFlight' = p")),
    ("deliver-wrong-address", "reordered_message", "Deliver any in-flight token to any process.", "negative-deliver-wrong-destination",
     lambda x: replace_once(x, "    /\\ inFlight = p\n    /\\ holder' = p",
                            "    /\\ inFlight # NoProc\n    /\\ holder' = p")),
    ("deliver-duplicates", "duplicate_message", "Delivery leaves the message in flight.", "negative-deliver-twice",
     lambda x: replace_once(x, "    /\\ inFlight' = NoProc\n    /\\ seenEpoch'",
                            "    /\\ inFlight' = inFlight\n    /\\ seenEpoch'")),
    ("drop-final", "fault_model_omission", "Permit loss in the final epoch.", "negative-drop-final",
     lambda x: replace_once(x, "    /\\ epoch < MaxEpoch\n    /\\ inFlight' = NoProc",
                            "    /\\ epoch <= MaxEpoch\n    /\\ inFlight' = NoProc")),
    ("timeout-with-token", "dropped_guard", "Advance timeout even while a token exists.", "negative-timeout-with-holder",
     lambda x: replace_once(x, '    /\\ holder = NoProc\n    /\\ inFlight = NoProc\n    /\\ timeout < MaxTimeout',
                            '    /\\ TRUE\n    /\\ TRUE\n    /\\ timeout < MaxTimeout')),
    ("regenerate-early", "dropped_guard", "Regenerate before the threshold.", "negative-regenerate-before-timeout",
     lambda x: replace_once(x, "    /\\ timeout = MaxTimeout\n    /\\ e = epoch + 1",
                            "    /\\ timeout <= MaxTimeout\n    /\\ e = epoch + 1")),
    ("regenerate-same-epoch", "stale_epoch", "Regenerate without advancing the epoch.", "negative-regenerate-wrong-epoch",
     lambda x: replace_once(x, "    /\\ e = epoch + 1\n    /\\ epoch' = e",
                            "    /\\ e = epoch\n    /\\ epoch' = e")),
    ("omit-delivery-fairness", "weakened_fairness", "Remove strong delivery fairness.", "candidate-liveness",
     lambda x: replace_once(x, "          /\\ SF_vars(Deliver(p))",
                            "          /\\ TRUE")),
    ("weak-send-fairness", "weakened_fairness", "Use weak rather than strong send fairness.", "candidate-liveness",
     lambda x: replace_once(x, "          /\\ SF_vars(Send(p))",
                            "          /\\ WF_vars(Send(p))")),
]

PRIVATE.joinpath("traces.yaml").write_text(
    yaml.safe_dump({"schema_version": "1.0", "task_id": TASK.name, "witnesses": positive + negative}, sort_keys=False),
    encoding="utf-8",
)

GOLDEN.mkdir(parents=True, exist_ok=True)
GOLDEN.joinpath("Solution.tla").write_text(source, encoding="utf-8")
GOLDEN.joinpath("Solution.cfg").write_text(TASK.joinpath("public/small.cfg").read_text(encoding="utf-8"), encoding="utf-8")
manifest = {
    "schema_version": "1.0",
    "entry_module": "Solution",
    "configurations": ["Solution.cfg"],
    "mode": "tla",
    "auxiliary_files": [],
}
GOLDEN.joinpath("submission.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

OUT.mkdir(parents=True, exist_ok=True)
records = []
for mutant_id, kind, description, distinguishing_witness, transform in transforms:
    directory = OUT / mutant_id
    directory.mkdir(parents=True, exist_ok=True)
    directory.joinpath("Solution.tla").write_text(transform(source), encoding="utf-8")
    directory.joinpath("Solution.cfg").write_text(GOLDEN.joinpath("Solution.cfg").read_text(encoding="utf-8"), encoding="utf-8")
    directory.joinpath("submission.json").write_text(GOLDEN.joinpath("submission.json").read_text(encoding="utf-8"), encoding="utf-8")
    records.append({
        "mutant_id": mutant_id,
        "kind": kind,
        "description": description,
        "changed_assumption": description,
        "distinguishing_witness": distinguishing_witness,
        "machine_distinguished": False,
        "audit_result_digest": None,
        "failed_gates": [],
    })

PRIVATE.joinpath("mutants.yaml").write_text(
    yaml.safe_dump({"schema_version": "1.0", "task_id": TASK.name, "mutants": records}, sort_keys=False),
    encoding="utf-8",
)
OUT.joinpath("generation.json").write_text(
    json.dumps({"positive": len(positive), "negative": len(negative), "mutants": len(records)}, indent=2) + "\n",
    encoding="utf-8",
)
