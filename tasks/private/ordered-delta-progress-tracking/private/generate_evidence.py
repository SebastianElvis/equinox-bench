from __future__ import annotations

import json
import shutil
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/private/ordered-delta-progress-tracking"
PRIVATE = TASK / "private"
MUTANTS = ROOT / "curation/mutants/ordered-delta-progress-tracking"
EXAMPLE = ROOT / "examples/submissions/ordered-delta-progress-tracking/golden"


ORACLE = r"""------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, Sequences, FiniteSets, TLC

CONSTANTS Node, InitialLow

ASSUME /\ Node # {}
       /\ InitialLow \in Nat \ {0}

Stage == {"low", "high"}
Vec == [Stage -> Int]
Zero == [s \in Stage |-> 0]

VecAdd(a, b) == [s \in Stage |-> a[s] + b[s]]

RECURSIVE SumSeq(_)
SumSeq(q) ==
  IF q = <<>> THEN Zero
  ELSE VecAdd(Head(q), SumSeq(Tail(q)))

RECURSIVE SumNodeVec(_, _)
SumNodeVec(nodes, f) ==
  IF nodes = {} THEN Zero
  ELSE
    LET n == CHOOSE x \in nodes : TRUE
    IN VecAdd(f[n], SumNodeVec(nodes \ {n}, f))

VARIABLES tokens, pending, pipe, estimate, used

vars == <<tokens, pending, pipe, estimate, used>>

InitialVec == [s \in Stage |-> IF s = "low" THEN InitialLow ELSE 0]

Incoming(dst) ==
  SumNodeVec(Node,
    [src \in Node |-> VecAdd(pending[src], SumSeq(pipe[src][dst]))])

NoPending == \A n \in Node : pending[n] = Zero
NoMessages == \A src, dst \in Node : pipe[src][dst] = <<>>
NoExecution == used = Node \/ tokens["low"] = 0

Init ==
  /\ tokens = InitialVec
  /\ pending = [n \in Node |-> Zero]
  /\ pipe = [src \in Node |-> [dst \in Node |-> <<>>]]
  /\ estimate = [n \in Node |-> InitialVec]
  /\ used = {}

Execute(n) ==
  /\ n \in Node
  /\ n \notin used
  /\ tokens["low"] > 0
  /\ tokens' = [tokens EXCEPT !["low"] = @ - 1, !["high"] = @ + 1]
  /\ pending' =
       [pending EXCEPT
          ![n]["low"] = @ - 1,
          ![n]["high"] = @ + 1]
  /\ used' = used \cup {n}
  /\ UNCHANGED <<pipe, estimate>>

AnnounceGain(n) ==
  /\ n \in Node
  /\ pending[n]["high"] > 0
  /\ LET delta == [s \in Stage |-> IF s = "high" THEN pending[n]["high"] ELSE 0]
     IN pipe' =
          [src \in Node |->
            IF src = n
              THEN [dst \in Node |-> Append(pipe[src][dst], delta)]
              ELSE pipe[src]]
  /\ pending' = [pending EXCEPT ![n]["high"] = 0]
  /\ UNCHANGED <<tokens, estimate, used>>

AnnounceLoss(n) ==
  /\ n \in Node
  /\ pending[n]["high"] = 0
  /\ pending[n]["low"] < 0
  /\ LET delta == [s \in Stage |-> IF s = "low" THEN pending[n]["low"] ELSE 0]
     IN pipe' =
          [src \in Node |->
            IF src = n
              THEN [dst \in Node |-> Append(pipe[src][dst], delta)]
              ELSE pipe[src]]
  /\ pending' = [pending EXCEPT ![n]["low"] = 0]
  /\ UNCHANGED <<tokens, estimate, used>>

Deliver(src, dst) ==
  /\ src \in Node
  /\ dst \in Node
  /\ pipe[src][dst] # <<>>
  /\ LET delta == Head(pipe[src][dst])
     IN estimate' = [estimate EXCEPT ![dst] = VecAdd(@, delta)]
  /\ pipe' = [pipe EXCEPT ![src][dst] = Tail(@)]
  /\ UNCHANGED <<tokens, pending, used>>

NodeStep(n) == Execute(n) \/ AnnounceGain(n) \/ AnnounceLoss(n)

Next ==
  \/ \E n \in Node : NodeStep(n)
  \/ \E src, dst \in Node : Deliver(src, dst)

TypeOK ==
  /\ tokens \in [Stage -> Nat]
  /\ pending \in [Node -> Vec]
  /\ pipe \in [Node -> [Node -> Seq(Vec)]]
  /\ estimate \in [Node -> Vec]
  /\ used \in SUBSET Node

Accounting ==
  \A dst \in Node : tokens = VecAdd(estimate[dst], Incoming(dst))

Safety ==
  /\ TypeOK
  /\ tokens["low"] + tokens["high"] = InitialLow
  /\ Accounting
  /\ \A dst \in Node : estimate[dst]["low"] = 0 => tokens["low"] = 0
  /\ \A n \in used : pending[n]["low"] <= 0
  /\ \A n \in Node : pending[n]["high"] >= 0

StateConstraint == TRUE

Fairness ==
  /\ \A n \in Node :
       /\ WF_vars(Execute(n))
       /\ WF_vars(AnnounceGain(n))
       /\ WF_vars(AnnounceLoss(n))
  /\ \A src, dst \in Node : WF_vars(Deliver(src, dst))

Spec == Init /\ [][Next]_vars /\ Fairness

Drained == NoExecution /\ NoPending /\ NoMessages
Liveness == <>Drained

Symmetry == Permutations(Node)

=============================================================================
"""


CHECK = r"""-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, Naturals, Integers, Sequences, FiniteSets, TLC

HiddenVars == <<tokens, pending, pipe, estimate, used>>
HiddenStage == {"low", "high"}
HiddenZero == [s \in HiddenStage |-> 0]
HiddenAdd(a, b) == [s \in HiddenStage |-> a[s] + b[s]]

RECURSIVE HiddenSumSeq(_)
HiddenSumSeq(q) ==
  IF q = <<>> THEN HiddenZero
  ELSE HiddenAdd(Head(q), HiddenSumSeq(Tail(q)))

RECURSIVE HiddenSumNodeVec(_, _)
HiddenSumNodeVec(nodes, f) ==
  IF nodes = {} THEN HiddenZero
  ELSE
    LET n == CHOOSE x \in nodes : TRUE
    IN HiddenAdd(f[n], HiddenSumNodeVec(nodes \ {n}, f))

HiddenInitialVec ==
  [s \in HiddenStage |-> IF s = "low" THEN InitialLow ELSE 0]

HiddenIncoming(dst) ==
  HiddenSumNodeVec(Node,
    [src \in Node |->
      HiddenAdd(pending[src], HiddenSumSeq(pipe[src][dst]))])

HiddenType == TypeOK

HiddenAccounting ==
  \A dst \in Node :
    tokens = HiddenAdd(estimate[dst], HiddenIncoming(dst))

HiddenSafety ==
  /\ TypeOK
  /\ tokens["low"] + tokens["high"] = InitialLow
  /\ HiddenAccounting
  /\ \A dst \in Node : estimate[dst]["low"] = 0 => tokens["low"] = 0
  /\ \A n \in Node : pending[n]["high"] >= 0

Chosen == CHOOSE n \in Node : TRUE
Other == CHOOSE n \in Node \ {Chosen} : TRUE

ReachExecute == used # {}
ReachGain == \E src, dst \in Node : Len(pipe[src][dst]) > 0 /\ Head(pipe[src][dst])["high"] > 0
ReachLoss == \E src, dst \in Node : Len(pipe[src][dst]) > 0 /\ Head(pipe[src][dst])["low"] < 0
ReachDeliver == \E n \in Node : estimate[n] # HiddenInitialVec
ReachDelayed == \E n \in Node : estimate[n] # tokens
ReachTwoQueued == \E src, dst \in Node : Len(pipe[src][dst]) = 2
ReachDrained ==
  /\ (used = Node \/ tokens["low"] = 0)
  /\ \A n \in Node : pending[n] = HiddenZero
  /\ \A src, dst \in Node : pipe[src][dst] = <<>>

NoExecute == ~ReachExecute
NoGain == ~ReachGain
NoLoss == ~ReachLoss
NoDeliver == ~ReachDeliver
NoDelayed == ~ReachDelayed
NoTwoQueued == ~ReachTwoQueued
NoDrained == ~ReachDrained

PublicNodeStep(n) == Execute(n) \/ AnnounceGain(n) \/ AnnounceLoss(n)
PublicStep ==
  \/ \E n \in Node : PublicNodeStep(n)
  \/ \E src, dst \in Node : Deliver(src, dst)

RequiredFairness ==
  /\ \A n \in Node :
       /\ WF_HiddenVars(Execute(n))
       /\ WF_HiddenVars(AnnounceGain(n))
       /\ WF_HiddenVars(AnnounceLoss(n))
  /\ \A src, dst \in Node : WF_HiddenVars(Deliver(src, dst))

FullyFairSpec ==
  /\ Init
  /\ [][PublicStep]_HiddenVars
  /\ RequiredFairness

NoExecuteNext ==
  \/ \E n \in Node : AnnounceGain(n) \/ AnnounceLoss(n)
  \/ \E src, dst \in Node : Deliver(src, dst)

NoExecuteSpec ==
  /\ Init
  /\ [][NoExecuteNext]_HiddenVars
  /\ \A n \in Node : WF_HiddenVars(AnnounceGain(n)) /\ WF_HiddenVars(AnnounceLoss(n))
  /\ \A src, dst \in Node : WF_HiddenVars(Deliver(src, dst))

NoAnnounceNext ==
  \/ \E n \in Node : Execute(n)
  \/ \E src, dst \in Node : Deliver(src, dst)

NoAnnounceSpec ==
  /\ Init
  /\ [][NoAnnounceNext]_HiddenVars
  /\ \A n \in Node : WF_HiddenVars(Execute(n))
  /\ \A src, dst \in Node : WF_HiddenVars(Deliver(src, dst))

NoDeliverNext ==
  \E n \in Node : Execute(n) \/ AnnounceGain(n) \/ AnnounceLoss(n)

NoDeliverSpec ==
  /\ Init
  /\ [][NoDeliverNext]_HiddenVars
  /\ \A n \in Node :
       /\ WF_HiddenVars(Execute(n))
       /\ WF_HiddenVars(AnnounceGain(n))
       /\ WF_HiddenVars(AnnounceLoss(n))

=============================================================================
"""


def cfg(nodes: str, initial: int, specification: str = "Spec",
        invariants: tuple[str, ...] = ("HiddenType", "HiddenSafety"),
        properties: tuple[str, ...] = ()) -> str:
    lines = [
        f"CONSTANTS Node = {nodes} InitialLow = {initial}",
        f"SPECIFICATION {specification}",
        "CONSTRAINT StateConstraint",
    ]
    lines.extend(f"INVARIANT {item}" for item in invariants)
    lines.extend(f"PROPERTY {item}" for item in properties)
    lines.append("CHECK_DEADLOCK FALSE")
    return "\n".join(lines) + "\n"


CONFIGS = {
    "success-small.cfg": cfg("{n0, n1}", 1),
    "success-medium.cfg": cfg("{n0, n1}", 2),
    "success-edge.cfg": cfg("{n0, n1, n2}", 1),
    "reach-execute.cfg": cfg("{n0, n1}", 1, invariants=("NoExecute",)),
    "reach-gain.cfg": cfg("{n0, n1}", 1, invariants=("NoGain",)),
    "reach-loss.cfg": cfg("{n0, n1}", 1, invariants=("NoLoss",)),
    "reach-deliver.cfg": cfg("{n0, n1}", 1, invariants=("NoDeliver",)),
    "reach-delayed.cfg": cfg("{n0, n1}", 1, invariants=("NoDelayed",)),
    "reach-two-queued.cfg": cfg("{n0, n1}", 1, invariants=("NoTwoQueued",)),
    "reach-drained.cfg": cfg("{n0, n1}", 1, invariants=("NoDrained",)),
    "liveness-candidate.cfg": cfg("{n0, n1}", 1, properties=("Liveness",)),
    "liveness-required.cfg": cfg("{n0, n1}", 1, properties=("RequiredFairness",)),
    "liveness-fair.cfg": cfg("{n0, n1}", 1, "FullyFairSpec", properties=("Liveness",)),
    "liveness-no-execute.cfg": cfg("{n0, n1}", 1, "NoExecuteSpec", invariants=(),
                                     properties=("Liveness",)),
    "liveness-no-announce.cfg": cfg("{n0, n1}", 1, "NoAnnounceSpec", invariants=(),
                                      properties=("Liveness",)),
    "liveness-no-deliver.cfg": cfg("{n0, n1}", 1, "NoDeliverSpec", invariants=(),
                                     properties=("Liveness",)),
}


def step(action: str, *arguments: str, post: dict | None = None) -> dict:
    return {"action": action, "arguments": list(arguments), "post": post or {}}


WITNESSES: list[dict] = []


def pos(identifier: str, description: str, steps: list[dict],
        config: str = "small") -> None:
    WITNESSES.append({
        "witness_id": identifier, "kind": "positive", "description": description,
        "steps": steps, "config": config, "machine_validated": False,
        "audit_result_digest": None,
    })


def neg(identifier: str, description: str, steps: list[dict],
        config: str = "small") -> None:
    WITNESSES.append({
        "witness_id": identifier, "kind": "negative", "description": description,
        "steps": steps, "config": config, "machine_validated": False,
        "audit_result_digest": None,
    })


E0 = step("Execute", "n0")
G0 = step("AnnounceGain", "n0")
L0 = step("AnnounceLoss", "n0")
D00 = step("Deliver", "n0", "n0")
D01 = step("Deliver", "n0", "n1")
E1 = step("Execute", "n1")
G1 = step("AnnounceGain", "n1")
L1 = step("AnnounceLoss", "n1")
D10 = step("Deliver", "n1", "n0")
D11 = step("Deliver", "n1", "n1")

pos("positive-execute", "One node consumes low and produces high.", [E0])
pos("positive-gain-broadcast", "The positive component is broadcast first.", [E0, G0])
pos("positive-gain-self-delivery", "The sender receives its own positive update.", [E0, G0, D00])
pos("positive-gain-remote-delivery", "A remote node receives the positive update.", [E0, G0, D01])
pos("positive-loss-after-gain", "The supported negative component is broadcast second.", [E0, G0, L0])
pos("positive-loss-self-delivery", "The self-channel preserves gain before loss.", [E0, G0, L0, D00, D00])
pos("positive-loss-remote-delivery", "A remote FIFO preserves gain before loss.", [E0, G0, L0, D01, D01])
pos("positive-full-drain", "One operation's information drains everywhere.",
    [E0, G0, L0, D00, D00, D01, D01])
pos("positive-other-executor", "Any declared node may execute.", [E1])
pos("positive-other-broadcast", "Another sender broadcasts to every receiver.", [E1, G1, L1])
pos("positive-other-full-drain", "Another sender's queues drain.",
    [E1, G1, L1, D10, D10, D11, D11])
pos("positive-two-executions", "Two nodes may execute when two records exist.", [E0, E1], "medium")
pos("positive-two-pending", "Two nodes independently accumulate deltas.", [E0, E1], "medium")
pos("positive-cross-broadcasts", "Distinct senders maintain distinct FIFO queues.",
    [E0, E1, G0, G1], "medium")
pos("positive-cross-delivery", "A receiver merges ordered updates from two senders.",
    [E0, E1, G0, G1, D00, D10], "medium")
pos("positive-two-drains", "All information from two operations can drain.",
    [E0, E1, G0, L0, G1, L1, D00, D00, D01, D01,
     D10, D10, D11, D11], "medium")
pos("positive-arbitrary-delay", "One receiver may lag while another advances.",
    [E0, G0, L0, D00])
pos("positive-loss-delayed", "Loss remains queued after gain delivery.",
    [E0, G0, L0, D01])
pos("positive-gain-before-loss-fifo", "The first of two queued updates is the gain.",
    [E0, G0, L0, D01])
pos("positive-edge-third-node", "A third node participates in the edge scope.",
    [step("Execute", "n2"), step("AnnounceGain", "n2"),
     step("AnnounceLoss", "n2"), step("Deliver", "n2", "n0"),
     step("Deliver", "n2", "n0")], "edge")
pos("positive-interleaved-delivery", "Broadcast and delivery interleave without global rounds.",
    [E0, G0, D01, L0, D00, D01, D00])

neg("negative-gain-before-execute", "No positive delta exists initially.", [G0])
neg("negative-loss-before-execute", "No negative delta exists initially.", [L0])
neg("negative-deliver-empty", "An empty channel cannot deliver.", [D01])
neg("negative-double-execute-small", "A consumed sole record cannot support another execution.", [E0, E1])
neg("negative-repeat-executor", "A node's bounded operation is one-shot.", [E0, E0], "medium")
neg("negative-loss-before-gain", "Consumption cannot be announced before production.", [E0, L0])
neg("negative-double-gain", "A sent positive component cannot be announced twice.", [E0, G0, G0])
neg("negative-double-loss", "A sent negative component cannot be announced twice.", [E0, G0, L0, L0])
neg("negative-self-deliver-twice-gain-only", "One queued gain is delivered once.", [E0, G0, D00, D00])
neg("negative-remote-deliver-twice-gain-only", "A remote gain is delivered once.", [E0, G0, D01, D01])
neg("negative-wrong-source", "A different sender has no queued update.", [E0, G0, D11])
neg("negative-wrong-destination", "Delivery on one destination does not populate another channel.", [E0, G0, D01, D10])
neg("negative-execute-after-drain", "No record remains after the only execution.", [E0, G0, L0, D00, D00, D01, D01, E1])
neg("negative-gain-after-loss", "The complete gain was already removed.", [E0, G0, L0, G0])
neg("negative-loss-after-drain", "The complete loss was already removed.", [E0, G0, L0, D00, D00, L0])
neg("negative-deliver-loss-before-gain", "FIFO does not select the second queued update first.",
    [E0, G0, L0, D01, D01, D01])
neg("negative-other-loss-before-gain", "Every sender obeys positive-before-negative.", [E1, L1])
neg("negative-other-double-execute", "The other sender is also one-shot.", [E1, E1], "medium")
neg("negative-cross-source-empty", "Broadcast does not create another sender's message.",
    [E0, G0, D10])
neg("negative-third-node-empty", "An idle third node has no outgoing update.",
    [E0, G0, step("Deliver", "n2", "n0")], "edge")
neg("negative-repeat-full-drain", "A fully drained channel stays empty.",
    [E0, G0, L0, D01, D01, D01])
neg("negative-loss-remote-third", "Only two messages exist on the sender-receiver FIFO.",
    [E0, G0, L0, D00, D00, D00])


CHECKS = [
    {"id": "execute-small", "gate": "execution", "module": "Check.tla",
     "config": "success-small.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "Small scope exhausts."},
    {"id": "execute-medium", "gate": "execution", "module": "Check.tla",
     "config": "success-medium.cfg", "expected": "success", "timeout_seconds": 600,
     "description": "Two-record scope exhausts."},
    {"id": "execute-edge", "gate": "execution", "module": "Check.tla",
     "config": "success-edge.cfg", "expected": "success", "timeout_seconds": 300,
     "description": "Three-node scope exhausts."},
    {"id": "reach-execute", "gate": "non_vacuity", "module": "Check.tla",
     "config": "reach-execute.cfg", "expected": "invariant_violation", "timeout_seconds": 120,
     "description": "Execute is reachable."},
    {"id": "reach-gain", "gate": "non_vacuity", "module": "Check.tla",
     "config": "reach-gain.cfg", "expected": "invariant_violation", "timeout_seconds": 120,
     "description": "Gain broadcast is reachable."},
    {"id": "reach-loss", "gate": "non_vacuity", "module": "Check.tla",
     "config": "reach-loss.cfg", "expected": "invariant_violation", "timeout_seconds": 120,
     "description": "Loss broadcast is reachable."},
    {"id": "reach-deliver", "gate": "non_vacuity", "module": "Check.tla",
     "config": "reach-deliver.cfg", "expected": "invariant_violation", "timeout_seconds": 120,
     "description": "Delivery changes a view."},
    {"id": "reach-delayed", "gate": "non_vacuity", "module": "Check.tla",
     "config": "reach-delayed.cfg", "expected": "invariant_violation", "timeout_seconds": 120,
     "description": "A local estimate can lag actual occupancy."},
    {"id": "reach-two-queued", "gate": "non_vacuity", "module": "Check.tla",
     "config": "reach-two-queued.cfg", "expected": "invariant_violation", "timeout_seconds": 120,
     "description": "A gain and loss coexist in one FIFO."},
    {"id": "reach-drained", "gate": "non_vacuity", "module": "Check.tla",
     "config": "reach-drained.cfg", "expected": "invariant_violation", "timeout_seconds": 120,
     "description": "The protocol can drain."},
    {"id": "positive-traces", "gate": "positive_inclusion", "module": "Check.tla",
     "config": "success-small.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "Intended bounded traces are admitted."},
    {"id": "negative-traces", "gate": "negative_exclusion", "module": "Check.tla",
     "config": "success-small.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "Invalid action sequences are excluded."},
    {"id": "bounded-inclusion", "gate": "under_specification", "module": "Check.tla",
     "config": "success-small.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "Oracle bounded behavior is included."},
    {"id": "bounded-exclusion", "gate": "over_specification", "module": "Check.tla",
     "config": "success-small.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "Projected behavior obeys hidden accounting."},
    {"id": "hidden-safety", "gate": "safety", "module": "Check.tla",
     "config": "success-small.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "Accounting and vacancy safety hold."},
    {"id": "candidate-liveness", "gate": "liveness", "module": "Check.tla",
     "config": "liveness-candidate.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "Candidate Spec drains."},
    {"id": "required-fairness", "gate": "liveness", "module": "Check.tla",
     "config": "liveness-required.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "Candidate Spec entails required fairness."},
    {"id": "fully-fair", "gate": "liveness", "module": "Check.tla",
     "config": "liveness-fair.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "Full required fairness drains."},
    {"id": "missing-execute", "gate": "liveness", "module": "Check.tla",
     "config": "liveness-no-execute.cfg", "expected": "temporal_violation", "timeout_seconds": 120,
     "description": "Without execution fairness, work may never start."},
    {"id": "missing-announce", "gate": "liveness", "module": "Check.tla",
     "config": "liveness-no-announce.cfg", "expected": "temporal_violation", "timeout_seconds": 120,
     "description": "Without announcement fairness, pending deltas remain."},
    {"id": "missing-deliver", "gate": "liveness", "module": "Check.tla",
     "config": "liveness-no-deliver.cfg", "expected": "temporal_violation", "timeout_seconds": 120,
     "description": "Without delivery fairness, messages remain."},
    {"id": "robustness-medium", "gate": "robustness", "module": "Check.tla",
     "config": "success-medium.cfg", "expected": "success", "timeout_seconds": 600,
     "description": "A second record preserves the verdict."},
    {"id": "robustness-edge", "gate": "robustness", "module": "Check.tla",
     "config": "success-edge.cfg", "expected": "success", "timeout_seconds": 300,
     "description": "A third node preserves the verdict."},
]


MUTATIONS = [
    ("execute-without-token", "dropped_guard", "Execute despite zero actual low records.",
     "Execution consumes only an existing record.", "negative-double-execute-small",
     lambda s: s.replace('  /\\ tokens["low"] > 0\n', '', 1)),
    ("repeat-execution", "dropped_guard", "Let one bounded node execute twice.",
     "Each node executes once.", "negative-repeat-executor",
     lambda s: s.replace('  /\\ n \\notin used\n', '', 1)),
    ("omit-actual-production", "reordered_message", "Consume without producing the high record.",
     "Every operation conserves records.", "positive-execute",
     lambda s: s.replace('![\"high\"] = @ + 1', '!["high"] = @', 1)),
    ("omit-pending-consumption", "missing_acknowledgement", "Do not record the local negative delta.",
     "Local pending information matches actual change.", "positive-execute",
     lambda s: s.replace('![n][\"low\"] = @ - 1', '![n]["low"] = @', 1)),
    ("loss-before-gain", "reordered_message", "Announce consumption while production remains pending.",
     "Positive information precedes supported negative information.", "negative-loss-before-gain",
     lambda s: s.replace('  /\\ pending[n]["high"] = 0\n', '', 1)),
    ("partial-broadcast", "missing_acknowledgement", "Append announcements only to the self-channel.",
     "Every update is broadcast to all nodes.", "positive-gain-remote-delivery",
     lambda s: s.replace(
         '[dst \\in Node |-> Append(pipe[src][dst], delta)]',
         '[dst \\in Node |-> IF dst = n THEN Append(pipe[src][dst], delta) ELSE pipe[src][dst]]')),
    ("retain-sent-gain", "duplicate_message", "Clear a sent gain to an invalid negative residue.",
     "Sent information is removed to zero.", "positive-gain-broadcast",
     lambda s: s.replace(
         '  /\\ pending\' = [pending EXCEPT ![n]["high"] = 0]\n',
         '  /\\ pending\' = [pending EXCEPT ![n]["high"] = -1]\n', 1)),
    ("retain-sent-loss", "duplicate_message", "Clear a sent loss to an invalid positive residue.",
     "Sent information is removed to zero.", "positive-loss-after-gain",
     lambda s: s.replace(
         '  /\\ pending\' = [pending EXCEPT ![n]["low"] = 0]\n',
         '  /\\ pending\' = [pending EXCEPT ![n]["low"] = 1]\n', 1)),
    ("lifo-delivery", "reordered_message", "Deliver the newest rather than oldest queued update.",
     "Each per-link channel is FIFO.", "positive-gain-before-loss-fifo",
     lambda s: s.replace(
         'LET delta == Head(pipe[src][dst])',
         'LET delta == pipe[src][dst][Len(pipe[src][dst])]', 1).replace(
         '![src][dst] = Tail(@)',
         '![src][dst] = SubSeq(@, 1, Len(@) - 1)', 1)),
    ("duplicate-delivery-effect", "duplicate_message", "Apply one dequeued update twice.",
     "Delivery applies each queued update exactly once.", "positive-gain-remote-delivery",
     lambda s: s.replace(
         '![dst] = VecAdd(@, delta)',
         '![dst] = VecAdd(@, VecAdd(delta, delta))', 1)),
    ("apply-to-sender", "reordered_message", "Apply an update to the sender's estimate.",
     "Delivery updates only the destination estimate.", "positive-gain-remote-delivery",
     lambda s: s.replace('![dst] = VecAdd(@, delta)', '![src] = VecAdd(@, delta)', 1)),
    ("omit-protocol-fairness", "weakened_fairness", "Remove all progress fairness.",
     "Enabled operation, announcement, and delivery actions are weakly fair.",
     "positive-full-drain",
     lambda s: s.replace(
         'Fairness ==\n  /\\ \\A n \\in Node :\n       /\\ WF_vars(Execute(n))\n'
         '       /\\ WF_vars(AnnounceGain(n))\n       /\\ WF_vars(AnnounceLoss(n))\n'
         '  /\\ \\A src, dst \\in Node : WF_vars(Deliver(src, dst))',
         'Fairness == TRUE')),
]


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> None:
    write(PRIVATE / "oracle/Solution.tla", ORACLE)
    write(PRIVATE / "Check.tla", CHECK)
    for name, text in CONFIGS.items():
        write(PRIVATE / name, text)
    write(PRIVATE / "traces.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": TASK.name, "witnesses": WITNESSES,
    }, sort_keys=False, width=120))
    write(PRIVATE / "checks.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": TASK.name,
        "positive_trace_count": sum(w["kind"] == "positive" for w in WITNESSES),
        "negative_trace_count": sum(w["kind"] == "negative" for w in WITNESSES),
        "minimum_mutants": len(MUTATIONS), "fairness_lasso_count": 6,
        "checks": CHECKS,
    }, sort_keys=False, width=120))
    fairness = {
        "schema_version": "1.0", "task_id": TASK.name, "cases": [
            {"case_id": "candidate-spec", "check_id": "candidate-liveness",
             "fairness_variant": "the candidate's exact declared fairness",
             "expected_liveness": True,
             "description": "The candidate Spec drains all enabled work and updates."},
            {"case_id": "required-fairness", "check_id": "required-fairness",
             "fairness_variant": "all required per-action weak fairness",
             "expected_liveness": True,
             "description": "The candidate Spec entails each required fairness formula."},
            {"case_id": "fully-fair", "check_id": "fully-fair",
             "fairness_variant": "all execution, announcement, and delivery actions weakly fair",
             "expected_liveness": True,
             "description": "Every finite computation and update drains."},
            {"case_id": "missing-execute", "check_id": "missing-execute",
             "fairness_variant": "announcement and delivery fairness only",
             "expected_liveness": False,
             "description": "Initial executable work may stutter forever."},
            {"case_id": "missing-announce", "check_id": "missing-announce",
             "fairness_variant": "execution and delivery fairness only",
             "expected_liveness": False,
             "description": "An unsent local delta may remain forever."},
            {"case_id": "missing-deliver", "check_id": "missing-deliver",
             "fairness_variant": "execution and announcement fairness only",
             "expected_liveness": False,
             "description": "A queued update may remain forever."},
        ],
    }
    write(PRIVATE / "fairness-lassos.yaml",
          yaml.safe_dump(fairness, sort_keys=False, width=120))
    if MUTANTS.exists():
        shutil.rmtree(MUTANTS)
    records = []
    for identifier, kind, description, assumption, witness, transform in MUTATIONS:
        mutated = transform(ORACLE)
        if mutated == ORACLE:
            raise RuntimeError(f"mutation did not change oracle: {identifier}")
        destination = MUTANTS / identifier
        write(destination / "Solution.tla", mutated)
        write(destination / "Solution.cfg",
              "CONSTANTS Node = {n0, n1} InitialLow = 1\n"
              "SPECIFICATION Spec\nCHECK_DEADLOCK FALSE\n")
        write(destination / "submission.json", json.dumps({
            "schema_version": "1.0", "entry_module": "Solution",
            "mode": "tla", "configurations": ["Solution.cfg"],
            "auxiliary_files": [],
        }, indent=2) + "\n")
        records.append({
            "mutant_id": identifier, "kind": kind, "description": description,
            "changed_assumption": assumption, "distinguishing_witness": witness,
            "machine_distinguished": False, "audit_result_digest": None,
            "failed_gates": [],
        })
    write(PRIVATE / "mutants.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": TASK.name, "mutants": records,
    }, sort_keys=False, width=120))
    write(EXAMPLE / "Solution.tla", ORACLE)
    write(EXAMPLE / "Solution.cfg",
          "CONSTANTS Node = {n0, n1} InitialLow = 1\n"
          "SPECIFICATION Spec\nCHECK_DEADLOCK FALSE\n")
    write(EXAMPLE / "submission.json", json.dumps({
        "schema_version": "1.0", "entry_module": "Solution",
        "mode": "tla", "configurations": ["Solution.cfg"],
        "auxiliary_files": [],
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
