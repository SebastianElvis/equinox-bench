#!/usr/bin/env python3
"""Generate dev-09 private evidence, configurations, and retained mutants."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
TASK = ROOT / "tasks/dev/asynchronous-byzantine-agreement"
PRIVATE = TASK / "private"
ORACLE = PRIVATE / "oracle/Solution.tla"
MUTANTS = ROOT / "curation/mutants/asynchronous-byzantine-agreement"


def step(action: str, *arguments: str) -> dict:
    return {"action": action, "arguments": list(arguments), "post": {}}


def witness(identifier: str, kind: str, description: str,
            steps: list[dict], config: str = "small") -> dict:
    return {
        "witness_id": identifier,
        "kind": kind,
        "description": description,
        "steps": steps,
        "config": config,
        "machine_validated": False,
        "audit_result_digest": None,
    }


B = step("Broadcast", "{n0, n1, n2}")
E0, E1, E2 = (step("SendEcho", p) for p in ("n0", "n1", "n2"))
RE00 = step("ReceiveEcho", "n0", "n0")
RE01 = step("ReceiveEcho", "n0", "n1")
RE02 = step("ReceiveEcho", "n0", "n2")
RE10 = step("ReceiveEcho", "n1", "n0")
RE11 = step("ReceiveEcho", "n1", "n1")
RE12 = step("ReceiveEcho", "n1", "n2")
RE20 = step("ReceiveEcho", "n2", "n0")
RE21 = step("ReceiveEcho", "n2", "n1")
RE22 = step("ReceiveEcho", "n2", "n2")
R0, R1, R2 = (step("SendReady", p) for p in ("n0", "n1", "n2"))
RR00 = step("ReceiveReady", "n0", "n0")
RR01 = step("ReceiveReady", "n0", "n1")
RR02 = step("ReceiveReady", "n0", "n2")
RR10 = step("ReceiveReady", "n1", "n0")
RR11 = step("ReceiveReady", "n1", "n1")
RR12 = step("ReceiveReady", "n1", "n2")
RR20 = step("ReceiveReady", "n2", "n0")
RR21 = step("ReceiveReady", "n2", "n1")
RR22 = step("ReceiveReady", "n2", "n2")
D0, D1, D2 = (step("Decide", p) for p in ("n0", "n1", "n2"))

echo0 = [B, E0, E1, E2, RE00, RE01, RE02]
ready0 = [*echo0, R0]
ready1 = [*ready0, RR10, step("ReceiveReady", "n1", "n3"), R1]
readyall = [*ready1, RR20, step("ReceiveReady", "n2", "n3"), R2]
deliver0 = [*ready1, RR00, RR01,
            step("ReceiveReady", "n0", "n3"), D0]
deliver1 = [*deliver0, RR11, D1]
faulty_relay_all = [
    step("Broadcast", "{n0, n1}"),
    E0, E1,
    RE00, RE01, step("ReceiveEcho", "n0", "n3"), R0,
    RR10, step("ReceiveReady", "n1", "n3"), R1,
    RR00, RR01, step("ReceiveReady", "n0", "n3"), D0,
    RR20, RR21, E2, R2,
    RR11, D1,
    RR22, D2,
]

positive = [
    witness("positive-correct-broadcast", "positive",
            "A correct transmitter initializes every correct participant.", [B]),
    witness("positive-initial-echo", "positive",
            "A process initialized by the transmitter sends ECHO.", [B, E0]),
    witness("positive-all-initial-echoes", "positive",
            "All initialized correct processes send ECHO.", [B, E0, E1, E2]),
    witness("positive-self-echo-receipt", "positive",
            "A correct process counts its authenticated self ECHO.",
            [B, E0, RE00]),
    witness("positive-correct-echo-receipt", "positive",
            "A sent correct ECHO reaches another correct process.",
            [B, E0, RE10]),
    witness("positive-faulty-echo-selective", "positive",
            "A Byzantine identity may send an ECHO to one receiver only.",
            [step("ReceiveEcho", "n0", "n3")]),
    witness("positive-echo-threshold", "positive",
            "Three distinct ECHO identities enable READY.", ready0),
    witness("positive-second-ready", "positive",
            "Another participant independently reaches the ECHO threshold.",
            ready1),
    witness("positive-all-ready", "positive",
            "Every correct participant can send READY.", readyall),
    witness("positive-correct-ready-receipt", "positive",
            "A sent correct READY reaches a correct receiver.",
            [*ready0, RR10]),
    witness("positive-faulty-ready-selective", "positive",
            "A Byzantine identity may send READY selectively.",
            [step("ReceiveReady", "n1", "n3")]),
    witness("positive-decision-threshold", "positive",
            "Three distinct READY identities enable a decision.", deliver0),
    witness("positive-relay-second-decision", "positive",
            "READY relay allows a second correct process to decide.",
            deliver1, "medium"),
    witness("positive-faulty-sender-relay-all", "positive",
            "One decision relays through READY amplification until all three correct identities decide.",
            faulty_relay_all, "medium"),
    witness("positive-faulty-sender-decision", "positive",
            "A selective faulty transmitter can still produce a threshold-backed decision.",
            deliver0, "medium"),
    witness("positive-faulty-sender-empty", "positive",
            "A faulty transmitter may initialize no correct process.",
            [step("Broadcast", "{}")], "medium"),
    witness("positive-faulty-sender-subset", "positive",
            "A faulty transmitter may initialize a strict subset.",
            [step("Broadcast", "{n0}")], "medium"),
    witness("positive-echo-from-ready-amplification", "positive",
            "Two READY receipts can amplify ECHO at a process omitted by a faulty sender.",
            [step("Broadcast", "{n0, n2}"), E0, E2,
             RE00, step("ReceiveEcho", "n0", "n2"),
             step("ReceiveEcho", "n0", "n3"), R0,
             step("ReceiveReady", "n1", "n3"),
             step("ReceiveReady", "n1", "n0"), E1], "medium"),
    witness("positive-ready-amplification", "positive",
            "Two READY receipts can amplify READY after ECHO.",
            [step("Broadcast", "{n0, n1, n2}"), E0, E1, E2,
             RE10, RE11, RE12, R1,
             step("ReceiveReady", "n0", "n3"),
             step("ReceiveReady", "n0", "n1"), R0], "medium"),
    witness("positive-singleton-echo", "positive",
            "The no-fault singleton sends ECHO after broadcast.",
            [step("Broadcast", "{n0}"), step("SendEcho", "n0")], "edge"),
    witness("positive-singleton-complete", "positive",
            "The no-fault singleton completes every phase.",
            [step("Broadcast", "{n0}"), step("SendEcho", "n0"),
             step("ReceiveEcho", "n0", "n0"), step("SendReady", "n0"),
             step("ReceiveReady", "n0", "n0"), step("Decide", "n0")], "edge"),
    witness("positive-echo-after-faulty-threshold", "positive",
            "A process omitted by a faulty transmitter can echo after three identities.",
            [step("Broadcast", "{n0, n1}"), E0, E1,
             step("ReceiveEcho", "n2", "n0"),
             step("ReceiveEcho", "n2", "n1"),
             step("ReceiveEcho", "n2", "n3"), E2], "medium"),
]

negative = [
    witness("negative-correct-broadcast-subset", "negative",
            "A correct transmitter cannot omit a correct process.",
            [step("Broadcast", "{}")]),
    witness("negative-broadcast-to-faulty", "negative",
            "The abstract initial recipient set contains only correct processes.",
            [step("Broadcast", "Faulty")]),
    witness("negative-repeat-broadcast", "negative",
            "The transmitter broadcasts at most once.", [B, B]),
    witness("negative-faulty-send-echo", "negative",
            "Faulty traffic is injected only through receive actions.",
            [step("SendEcho", "n3")]),
    witness("negative-echo-without-evidence", "negative",
            "A non-initialized process cannot send ECHO without a threshold.",
            [step("SendEcho", "n0")]),
    witness("negative-repeat-echo", "negative",
            "A correct process sends ECHO at most once.", [B, E0, E0]),
    witness("negative-unsent-correct-echo", "negative",
            "A receiver cannot invent a correct ECHO.",
            [B, step("ReceiveEcho", "n0", "n1")]),
    witness("negative-duplicate-echo-receipt", "negative",
            "A receiver counts each ECHO identity once.",
            [B, E0, RE00, RE00]),
    witness("negative-faulty-echo-receiver", "negative",
            "Only correct receiver state is modeled.",
            [step("ReceiveEcho", "n3", "n3")]),
    witness("negative-ready-before-echo", "negative",
            "A process cannot send READY before it has sent ECHO.",
            [step("ReceiveReady", "n0", "n3"),
             step("ReceiveReady", "n0", "n1"), R0]),
    witness("negative-ready-insufficient-echo", "negative",
            "Two ECHO identities are below the four-node READY threshold.",
            [B, E0, E1, RE00, RE01, R0]),
    witness("negative-repeat-ready", "negative",
            "A correct process sends READY at most once.",
            [*ready0, R0]),
    witness("negative-unsent-correct-ready", "negative",
            "A receiver cannot invent a correct READY.",
            [step("ReceiveReady", "n0", "n1")]),
    witness("negative-duplicate-ready-receipt", "negative",
            "A receiver counts each READY identity once.",
            [*ready0, RR00, RR00]),
    witness("negative-faulty-ready-receiver", "negative",
            "Only correct receiver state is modeled.",
            [step("ReceiveReady", "n3", "n3")]),
    witness("negative-decide-before-ready", "negative",
            "A process cannot decide before sending READY.", [D0]),
    witness("negative-decide-two-ready", "negative",
            "Two READY identities are below the decision threshold.",
            [*readyall, RR00, RR01, D0]),
    witness("negative-repeat-decision", "negative",
            "A process decides at most once.", [*deliver0, D0]),
    witness("negative-faulty-decision", "negative",
            "The model exposes decisions only for correct processes.",
            [step("Decide", "n3")]),
    witness("negative-node-out-of-domain", "negative",
            "An undeclared identity cannot send a protocol message.",
            [step("ReceiveEcho", "n0", "n4")]),
    witness("negative-singleton-ready-before-receipt", "negative",
            "Even at T=0, READY needs one ECHO receipt.",
            [step("Broadcast", "{n0}"), step("SendEcho", "n0"),
             step("SendReady", "n0")], "edge"),
]

SMALL = """CONSTANTS
  Node = {n0, n1, n2, n3}
  Faulty = {n3}
  Sender = n0
  T = 1
  MaxEchoReceipts = 3
  MaxReadyReceipts = 5
"""
MEDIUM = """CONSTANTS
  Node = {n0, n1, n2, n3}
  Faulty = {n3}
  Sender = n3
  T = 1
  MaxEchoReceipts = 3
  MaxReadyReceipts = 9
"""
EDGE = """CONSTANTS
  Node = {n0}
  Faulty = {}
  Sender = n0
  T = 0
  MaxEchoReceipts = 1
  MaxReadyReceipts = 1
"""
SCENARIO_CORRECT = """CONSTANTS
  Node = {n0, n1, n2, n3}
  Faulty = {n3}
  Sender = n0
  T = 1
  MaxEchoReceipts = 9
  MaxReadyReceipts = 9
  P0 = n0
  P1 = n1
  P2 = n2
  F = n3
"""
SCENARIO_CORRECT_PERMUTED = """CONSTANTS
  Node = {n0, n1, n2, n3}
  Faulty = {n3}
  Sender = n2
  T = 1
  MaxEchoReceipts = 9
  MaxReadyReceipts = 9
  P0 = n2
  P1 = n0
  P2 = n1
  F = n3
"""
SCENARIO_FAULTY = """CONSTANTS
  Node = {n0, n1, n2, n3}
  Faulty = {n3}
  Sender = n3
  T = 1
  MaxEchoReceipts = 3
  MaxReadyReceipts = 9
  P0 = n0
  P1 = n1
  P2 = n2
  F = n3
"""


def cfg(constants: str, spec: str = "Spec",
        invariants: tuple[str, ...] = ("HiddenSafety",),
        properties: tuple[str, ...] = ()) -> str:
    lines = [constants.rstrip(), "", f"SPECIFICATION {spec}",
             "CONSTRAINT StateConstraint"]
    lines.extend(f"INVARIANT {item}" for item in invariants)
    lines.extend(f"PROPERTY {item}" for item in properties)
    lines.append("CHECK_DEADLOCK FALSE")
    return "\n".join(lines) + "\n"


def write(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def render_scenario_next(name: str, actions: list[dict]) -> str:
    branches = []
    for index, action in enumerate(actions):
        call = f"{action['action']}({', '.join(action['arguments'])})"
        branches.append(
            f"    \\/ /\\ scenarioStep = {index}\n"
            f"       /\\ {call}\n"
            f"       /\\ scenarioStep' = {index + 1}"
        )
    return f"{name} ==\n" + "\n".join(branches)


correct_scenario = [
    step("Broadcast", "{P0, P1, P2}"),
    *(step("SendEcho", p) for p in ("P0", "P1", "P2")),
    *(
        step("ReceiveEcho", receiver, sender)
        for receiver in ("P0", "P1", "P2")
        for sender in ("P0", "P1", "P2")
    ),
    *(step("SendReady", p) for p in ("P0", "P1", "P2")),
    *(
        step("ReceiveReady", receiver, sender)
        for receiver in ("P0", "P1", "P2")
        for sender in ("P0", "P1", "P2")
    ),
    *(step("Decide", p) for p in ("P0", "P1", "P2")),
]

faulty_scenario = [
    step("Broadcast", "{P0, P1}"),
    step("SendEcho", "P0"),
    step("SendEcho", "P1"),
    step("ReceiveEcho", "P0", "P0"),
    step("ReceiveEcho", "P0", "P1"),
    step("ReceiveEcho", "P0", "F"),
    step("SendReady", "P0"),
    step("ReceiveReady", "P1", "P0"),
    step("ReceiveReady", "P1", "F"),
    step("SendReady", "P1"),
    step("ReceiveReady", "P0", "P0"),
    step("ReceiveReady", "P0", "P1"),
    step("ReceiveReady", "P0", "F"),
    step("Decide", "P0"),
    step("ReceiveReady", "P2", "P0"),
    step("ReceiveReady", "P2", "P1"),
    step("SendEcho", "P2"),
    step("SendReady", "P2"),
    step("ReceiveReady", "P1", "P1"),
    step("Decide", "P1"),
    step("ReceiveReady", "P2", "P2"),
    step("Decide", "P2"),
]


def scenario_module() -> str:
    observable = (
        "<<started, initSeen, sentEcho, sentReady, receivedEcho, "
        "receivedReady, decided, scenarioStep>>"
    )
    return "\n\n".join([
        "---------------------- MODULE BroadcastScenarios ----------------------\n"
        "EXTENDS Solution\n\n"
        "CONSTANTS P0, P1, P2, F\n"
        "VARIABLE scenarioStep\n\n"
        f"ScenarioVars == {observable}",
        "CorrectScenarioInit ==\n"
        "    /\\ Init\n"
        "    /\\ Sender = P0\n"
        "    /\\ Faulty = {F}\n"
        "    /\\ scenarioStep = 0",
        render_scenario_next("CorrectScenarioNext", correct_scenario),
        "CorrectScenarioSpec ==\n"
        "    /\\ CorrectScenarioInit\n"
        "    /\\ [][CorrectScenarioNext]_ScenarioVars\n"
        "    /\\ WF_ScenarioVars(CorrectScenarioNext)",
        "CorrectScenarioTarget ==\n"
        f"    /\\ scenarioStep = {len(correct_scenario)}\n"
        "    /\\ initSeen = Node \\ Faulty\n"
        "    /\\ decided = Node \\ Faulty\n"
        "CorrectScenarioCompletes == <>CorrectScenarioTarget",
        "FaultyScenarioInit ==\n"
        "    /\\ Init\n"
        "    /\\ Sender = F\n"
        "    /\\ Faulty = {F}\n"
        "    /\\ scenarioStep = 0",
        render_scenario_next("FaultyScenarioNext", faulty_scenario),
        "FaultyScenarioSpec ==\n"
        "    /\\ FaultyScenarioInit\n"
        "    /\\ [][FaultyScenarioNext]_ScenarioVars\n"
        "    /\\ WF_ScenarioVars(FaultyScenarioNext)",
        "FaultyScenarioTarget ==\n"
        f"    /\\ scenarioStep = {len(faulty_scenario)}\n"
        "    /\\ initSeen = {P0, P1}\n"
        "    /\\ P2 \\notin initSeen\n"
        "    /\\ decided = Node \\ Faulty\n"
        "FaultyScenarioCompletes == <>FaultyScenarioTarget",
        "=" * 72 + "\n",
    ])


MUTATIONS = [
    ("partial-correct-broadcast", "dropped_guard",
     "A correct transmitter may initialize only a subset.",
     "negative-correct-broadcast-subset",
     "/\\ Sender \\in Correct => recipients = Correct",
     "/\\ TRUE"),
    ("repeat-broadcast", "dropped_guard",
     "The transmitter may initialize the protocol repeatedly.",
     "negative-repeat-broadcast", "/\\ ~started", "/\\ TRUE"),
    ("faulty-send-echo", "fault_model_omission",
     "A faulty identity is inserted into the correct sent-ECHO set.",
     "negative-faulty-send-echo", "/\\ p \\in Correct\n  /\\ p \\notin sentEcho",
     "/\\ p \\in Node\n  /\\ p \\notin sentEcho"),
    ("weak-echo-threshold", "quorum_threshold",
     "ECHO amplification is enabled one identity too early.",
     "negative-ready-insufficient-echo",
     "Cardinality(receivedEcho[p]) >= GuardEcho",
     "Cardinality(receivedEcho[p]) >= GuardEcho - 1"),
    ("strict-echo-threshold", "quorum_threshold",
     "ECHO amplification waits for one extra identity.",
     "positive-echo-after-faulty-threshold",
     "Cardinality(receivedEcho[p]) >= GuardEcho",
     "Cardinality(receivedEcho[p]) >= GuardEcho + 1"),
    ("forge-correct-echo", "fault_model_omission",
     "A receiver may invent an ECHO attributed to a correct process.",
     "negative-unsent-correct-echo",
     "/\\ sender \\in sentEcho \\/ sender \\in Faulty",
     "/\\ TRUE"),
    ("ready-before-echo", "split_atomic_action",
     "READY no longer requires the local ECHO stage.",
     "negative-ready-before-echo", "/\\ p \\in sentEcho\n  /\\ p \\notin sentReady",
     "/\\ p \\in Correct\n  /\\ p \\notin sentReady"),
    ("weak-ready-amplification", "quorum_threshold",
     "One Byzantine READY is sufficient to amplify READY.",
     "negative-ready-insufficient-echo",
     "Cardinality(receivedReady[p]) >= GuardReady",
     "Cardinality(receivedReady[p]) >= T"),
    ("forge-correct-ready", "fault_model_omission",
     "A receiver may invent READY attributed to a correct process.",
     "negative-unsent-correct-ready",
     "/\\ sender \\in sentReady \\/ sender \\in Faulty",
     "/\\ TRUE"),
    ("weak-decision-threshold", "quorum_threshold",
     "Two READY identities decide in the four-node scope.",
     "negative-decide-two-ready",
     "Cardinality(receivedReady[p]) >= GuardDecide",
     "Cardinality(receivedReady[p]) >= 2 * T"),
    ("strict-decision-threshold", "quorum_threshold",
     "Decision waits for one extra identity.",
     "positive-decision-threshold",
     "Cardinality(receivedReady[p]) >= GuardDecide",
     "Cardinality(receivedReady[p]) >= GuardDecide + 1"),
    ("duplicate-echo-counting", "duplicate_message",
     "A duplicate ECHO identity may be counted again.",
     "negative-duplicate-echo-receipt",
     "/\\ sender \\notin receivedEcho[receiver]",
     "/\\ TRUE"),
    ("omit-echo-receive-fairness", "weakened_fairness",
     "Correct ECHO delivery need not progress.",
     "positive-all-ready",
     "/\\ \\A receiver \\in Correct, sender \\in Correct :\n       WF_vars(ReceiveEcho(receiver, sender))",
     "/\\ TRUE"),
    ("omit-decide-fairness", "weakened_fairness",
     "An enabled correct decision need not occur.",
     "positive-decision-threshold",
     "/\\ \\A p \\in Correct : WF_vars(Decide(p))",
     "/\\ TRUE"),
]


def make_configs() -> None:
    write(PRIVATE / "success-small.cfg", cfg(SMALL))
    write(PRIVATE / "success-medium.cfg", cfg(MEDIUM))
    write(PRIVATE / "success-edge.cfg",
          cfg(EDGE, properties=("HiddenLiveness",)))
    reaches = {
        "broadcast": "NoBroadcast", "echo": "NoEcho",
        "echo-receipt": "NoEchoReceipt", "ready": "NoReady",
        "ready-receipt": "NoReadyReceipt", "decision": "NoDecision",
        "faulty-echo": "NoFaultyEchoReceipt",
        "faulty-ready": "NoFaultyReadyReceipt",
    }
    for name, invariant in reaches.items():
        constants = MEDIUM if name.startswith("faulty") else SMALL
        write(PRIVATE / f"reach-{name}.cfg",
              cfg(constants, invariants=(invariant,)))
    write(PRIVATE / "liveness-candidate.cfg",
          cfg(EDGE, invariants=(), properties=("HiddenLiveness",)))
    write(PRIVATE / "liveness-required.cfg",
          cfg(EDGE, invariants=(), properties=("HiddenRequiredFairness",)))
    write(PRIVATE / "liveness-fair.cfg",
          cfg(EDGE, spec="HiddenFairSpec", invariants=(),
              properties=("HiddenLiveness",)))
    write(PRIVATE / "liveness-correct-four.cfg",
          cfg(SCENARIO_CORRECT, spec="CorrectScenarioSpec", invariants=(),
              properties=("CorrectScenarioCompletes",)))
    write(PRIVATE / "liveness-faulty-relay-four.cfg",
          cfg(SCENARIO_FAULTY, spec="FaultyScenarioSpec", invariants=(),
              properties=("FaultyScenarioCompletes",)))
    write(PRIVATE / "robustness-correct-permuted.cfg",
          cfg(SCENARIO_CORRECT_PERMUTED, spec="CorrectScenarioSpec",
              invariants=(), properties=("CorrectScenarioCompletes",)))
    write(PRIVATE / "liveness-no-fair.cfg",
          cfg(EDGE, spec="NoFairSpec", invariants=(),
              properties=("HiddenValidity",)))
    write(PRIVATE / "liveness-no-echo-receive.cfg",
          cfg(EDGE, spec="NoEchoReceiveFairSpec", invariants=(),
              properties=("HiddenValidity",)))
    write(PRIVATE / "liveness-no-ready-receive.cfg",
          cfg(EDGE, spec="NoReadyReceiveFairSpec", invariants=(),
              properties=("HiddenValidity",)))
    write(PRIVATE / "liveness-no-decide.cfg",
          cfg(EDGE, spec="NoDecideFairSpec", invariants=(),
              properties=("HiddenValidity",)))


def make_checks() -> None:
    checks = []

    def add(identifier: str, gate: str, config: str, expected: str,
            description: str, timeout: int = 120,
            module: str = "Check.tla") -> None:
        checks.append({
            "id": identifier, "gate": gate, "module": module,
            "config": config, "expected": expected,
            "timeout_seconds": timeout, "description": description,
        })

    add("execute-small", "execution", "success-small.cfg", "success",
        "Correct-transmitter four-node scope exhausts.")
    add("execute-medium", "execution", "success-medium.cfg", "success",
        "Faulty-transmitter four-node scope exhausts.", 600)
    add("execute-edge", "execution", "success-edge.cfg", "success",
        "No-fault singleton scope exhausts.")
    for name in ("broadcast", "echo", "echo-receipt", "ready",
                 "ready-receipt", "decision", "faulty-echo", "faulty-ready"):
        add(f"reach-{name}", "non_vacuity", f"reach-{name}.cfg",
            "invariant_violation", f"The {name} behavior is reachable.")
    add("positive-traces", "positive_inclusion", "success-small.cfg",
        "success", "All intended trace witnesses are admitted.")
    add("negative-traces", "negative_exclusion", "success-small.cfg",
        "success", "All near-miss traces are excluded.")
    add("bounded-inclusion", "under_specification", "success-small.cfg",
        "success", "The oracle bounded basis is included.")
    add("bounded-exclusion", "over_specification", "success-small.cfg",
        "success", "Projected candidate behavior stays inside the oracle.")
    add("hidden-safety", "safety", "success-small.cfg", "success",
        "Authentication, thresholds, validity, and unforgeability hold.")
    add("candidate-liveness", "liveness", "liveness-candidate.cfg",
        "success", "Candidate fairness proves validity and relay.")
    add("required-fairness", "liveness", "liveness-required.cfg",
        "success", "Candidate entails every required weak-fairness formula.")
    add("fully-fair", "liveness", "liveness-fair.cfg", "success",
        "The hidden specification completes under independently imposed required fairness.")
    add("correct-four-progress", "liveness", "liveness-correct-four.cfg",
        "success",
        "A constrained N=4,T=1 correct-transmitter execution reaches decisions at all three correct identities.",
        module="BroadcastScenarios.tla")
    add("faulty-four-relay", "liveness", "liveness-faulty-relay-four.cfg",
        "success",
        "After one decision, READY amplification wakes an omitted correct identity and relays to all three.",
        module="BroadcastScenarios.tla")
    add("missing-all-fairness", "liveness", "liveness-no-fair.cfg",
        "temporal_violation", "Without fairness, broadcast may stutter.")
    add("missing-echo-receive", "liveness",
        "liveness-no-echo-receive.cfg", "temporal_violation",
        "Without ECHO delivery fairness, READY may remain disabled.")
    add("missing-ready-receive", "liveness",
        "liveness-no-ready-receive.cfg", "temporal_violation",
        "Without READY delivery fairness, decision may remain disabled.")
    add("missing-decide", "liveness", "liveness-no-decide.cfg",
        "temporal_violation", "Without decision fairness, acceptance may stall.")
    add("robustness-medium", "robustness", "success-medium.cfg", "success",
        "A faulty transmitter preserves the expected verdict.", 600)
    add("robustness-edge", "robustness", "success-edge.cfg", "success",
        "The no-fault singleton preserves the expected verdict.")
    add("robustness-permuted", "robustness",
        "robustness-correct-permuted.cfg", "success",
        "Permuting the correct-transmitter and correct-recipient identities preserves all-three completion.",
        module="BroadcastScenarios.tla")
    payload = {
        "schema_version": "1.0",
        "task_id": "asynchronous-byzantine-agreement",
        "positive_trace_count": len(positive),
        "negative_trace_count": len(negative),
        "minimum_mutants": 12,
        "fairness_lasso_count": 7,
        "checks": checks,
    }
    write(PRIVATE / "checks.yaml",
          yaml.safe_dump(payload, sort_keys=False, width=120))
    cases = [
        ("candidate", "candidate-liveness", "candidate fairness", True),
        ("required", "required-fairness", "required per-action fairness", True),
        ("fully-fair", "fully-fair", "all required fairness", True),
        ("no-fair", "missing-all-fairness", "no fairness", False),
        ("no-echo-receive", "missing-echo-receive",
         "ECHO delivery fairness omitted", False),
        ("no-ready-receive", "missing-ready-receive",
         "READY delivery fairness omitted", False),
        ("no-decide", "missing-decide", "decision fairness omitted", False),
    ]
    write(PRIVATE / "fairness-lassos.yaml", yaml.safe_dump({
        "schema_version": "1.0",
        "task_id": "asynchronous-byzantine-agreement",
        "cases": [{
            "case_id": cid, "check_id": check,
            "fairness_variant": variant, "expected_liveness": expected,
            "description": f"Controlled single-candidate broadcast lasso: {variant}.",
        } for cid, check, variant, expected in cases],
    }, sort_keys=False, width=120))


def make_mutants() -> None:
    oracle = ORACLE.read_text(encoding="utf-8")
    if MUTANTS.exists():
        shutil.rmtree(MUTANTS)
    MUTANTS.mkdir(parents=True)
    metadata = []
    for identifier, kind, description, trace, old, new in MUTATIONS:
        assert old in oracle, identifier
        directory = MUTANTS / identifier
        directory.mkdir()
        write(directory / "Solution.tla", oracle.replace(old, new, 1))
        shutil.copy2(TASK / "public/small.cfg", directory / "Solution.cfg")
        write(directory / "submission.json", json.dumps({
            "schema_version": "1.0", "entry_module": "Solution",
            "configurations": ["Solution.cfg"], "mode": "tla",
            "auxiliary_files": [],
        }, indent=2) + "\n")
        metadata.append({
            "mutant_id": identifier, "kind": kind,
            "description": description,
            "changed_assumption": description,
            "distinguishing_witness": trace,
            "machine_distinguished": False,
            "audit_result_digest": None, "failed_gates": [],
        })
    write(PRIVATE / "mutants.yaml", yaml.safe_dump({
        "schema_version": "1.0",
        "task_id": "asynchronous-byzantine-agreement",
        "mutants": metadata,
    }, sort_keys=False, width=120))


def main() -> None:
    make_configs()
    write(PRIVATE / "BroadcastScenarios.tla", scenario_module())
    write(PRIVATE / "traces.yaml", yaml.safe_dump({
        "schema_version": "1.0",
        "task_id": "asynchronous-byzantine-agreement",
        "witnesses": positive + negative,
    }, sort_keys=False, width=120))
    make_checks()
    make_mutants()
    digest = hashlib.sha256(ORACLE.read_bytes()).hexdigest()
    print(f"generated {len(positive)} positive and {len(negative)} negative traces")
    print(f"generated {len(MUTATIONS)} mutants")
    print(f"oracle sha256:{digest}")


if __name__ == "__main__":
    main()
