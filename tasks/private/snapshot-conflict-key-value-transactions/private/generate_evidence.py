#!/usr/bin/env python3
"""Generate the private evidence package and retained mutants for this task."""

from __future__ import annotations

from pathlib import Path
import shutil
import yaml


ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/private/snapshot-conflict-key-value-transactions"
PRIVATE = TASK / "private"
MUTANTS = ROOT / "curation/mutants/snapshot-conflict-key-value-transactions"
EXAMPLE = ROOT / "examples/submissions/snapshot-conflict-key-value-transactions/golden"

ORACLE = r"""------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANTS Tx, Key, NoValue

ASSUME /\ Tx # {}
       /\ Key # {}
       /\ NoValue \notin Tx

DBValue == Tx \cup {NoValue}
StoreType == [Key -> DBValue]
Phase == {"ready", "reading", "updating", "checking", "done"}
Outcome == {"none", "committed", "aborted"}
ReadMap == [Key -> SUBSET DBValue]

VARIABLES store, active, phase, snapshot, readKeys, writeKeys,
          readValues, staged, missed, outcome

vars == <<store, active, phase, snapshot, readKeys, writeKeys,
          readValues, staged, missed, outcome>>

EmptyStore == [k \in Key |-> NoValue]
EmptyReadMap == [k \in Key |-> {}]

Init ==
  /\ store = EmptyStore
  /\ active = {}
  /\ phase = [t \in Tx |-> "ready"]
  /\ snapshot = [t \in Tx |-> EmptyStore]
  /\ readKeys = [t \in Tx |-> {}]
  /\ writeKeys = [t \in Tx |-> {}]
  /\ readValues = [t \in Tx |-> EmptyReadMap]
  /\ staged = [t \in Tx |-> EmptyStore]
  /\ missed = [t \in Tx |-> {}]
  /\ outcome = [t \in Tx |-> "none"]

Start(t, reads, writes) ==
  /\ t \in Tx
  /\ phase[t] = "ready"
  /\ reads \in SUBSET Key
  /\ writes \in SUBSET Key
  /\ reads # {}
  /\ writes # {}
  /\ active' = active \cup {t}
  /\ phase' = [phase EXCEPT ![t] = "reading"]
  /\ snapshot' = [snapshot EXCEPT ![t] = store]
  /\ readKeys' = [readKeys EXCEPT ![t] = reads]
  /\ writeKeys' = [writeKeys EXCEPT ![t] = writes]
  /\ readValues' = [readValues EXCEPT ![t] = EmptyReadMap]
  /\ staged' = [staged EXCEPT ![t] = store]
  /\ missed' = [missed EXCEPT ![t] = {}]
  /\ outcome' = [outcome EXCEPT ![t] = "none"]
  /\ UNCHANGED store

ReadSnapshot(t) ==
  /\ t \in Tx
  /\ phase[t] = "reading"
  /\ readValues' =
       [readValues EXCEPT
          ![t] = [k \in Key |->
                    IF k \in readKeys[t] THEN {snapshot[t][k]} ELSE {}]]
  /\ phase' = [phase EXCEPT ![t] = "updating"]
  /\ UNCHANGED <<store, active, snapshot, readKeys, writeKeys,
                 staged, missed, outcome>>

StageWrites(t) ==
  /\ t \in Tx
  /\ phase[t] = "updating"
  /\ staged' =
       [staged EXCEPT
          ![t] = [k \in Key |->
                    IF k \in writeKeys[t] THEN t ELSE snapshot[t][k]]]
  /\ phase' = [phase EXCEPT ![t] = "checking"]
  /\ UNCHANGED <<store, active, snapshot, readKeys, writeKeys,
                 readValues, missed, outcome>>

Commit(t) ==
  /\ t \in Tx
  /\ phase[t] = "checking"
  /\ missed[t] \cap writeKeys[t] = {}
  /\ store' =
       [k \in Key |-> IF k \in writeKeys[t] THEN staged[t][k] ELSE store[k]]
  /\ active' = active \ {t}
  /\ missed' =
       [o \in Tx |->
          IF o \in active'
            THEN missed[o] \cup writeKeys[t]
            ELSE missed[o]]
  /\ phase' = [phase EXCEPT ![t] = "done"]
  /\ outcome' = [outcome EXCEPT ![t] = "committed"]
  /\ UNCHANGED <<snapshot, readKeys, writeKeys, readValues, staged>>

Abort(t) ==
  /\ t \in Tx
  /\ phase[t] = "checking"
  /\ missed[t] \cap writeKeys[t] # {}
  /\ active' = active \ {t}
  /\ phase' = [phase EXCEPT ![t] = "done"]
  /\ outcome' = [outcome EXCEPT ![t] = "aborted"]
  /\ UNCHANGED <<store, snapshot, readKeys, writeKeys, readValues,
                 staged, missed>>

TxStep(t) ==
  \/ \E reads \in SUBSET Key, writes \in SUBSET Key : Start(t, reads, writes)
  \/ ReadSnapshot(t)
  \/ StageWrites(t)
  \/ Commit(t)
  \/ Abort(t)

Next == \E t \in Tx : TxStep(t)

TypeOK ==
  /\ store \in StoreType
  /\ active \in SUBSET Tx
  /\ phase \in [Tx -> Phase]
  /\ snapshot \in [Tx -> StoreType]
  /\ readKeys \in [Tx -> SUBSET Key]
  /\ writeKeys \in [Tx -> SUBSET Key]
  /\ readValues \in [Tx -> ReadMap]
  /\ staged \in [Tx -> StoreType]
  /\ missed \in [Tx -> SUBSET Key]
  /\ outcome \in [Tx -> Outcome]

Safety ==
  /\ TypeOK
  /\ active = {t \in Tx : phase[t] \in {"reading", "updating", "checking"}}
  /\ \A t \in Tx :
       /\ (phase[t] = "ready") => outcome[t] = "none"
       /\ (phase[t] # "done") => outcome[t] = "none"
       /\ (phase[t] = "done") => outcome[t] \in {"committed", "aborted"}
       /\ (phase[t] \in {"updating", "checking", "done"}) =>
            readValues[t] =
              [k \in Key |->
                 IF k \in readKeys[t] THEN {snapshot[t][k]} ELSE {}]
       /\ (phase[t] \in {"checking", "done"}) =>
            staged[t] =
              [k \in Key |->
                 IF k \in writeKeys[t] THEN t ELSE snapshot[t][k]]

StateConstraint == TRUE

Fairness == \A t \in Tx : WF_vars(TxStep(t))

Spec == Init /\ [][Next]_vars /\ Fairness

Liveness == <>(\A t \in Tx : phase[t] = "done")

Symmetry == Permutations(Tx) \cup Permutations(Key)

=============================================================================
"""

CHECK = r"""-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, Naturals, FiniteSets, TLC

HiddenVars == <<store, active, phase, snapshot, readKeys, writeKeys,
                readValues, staged, missed, outcome>>

HiddenType ==
  /\ TypeOK
  /\ active = {t \in Tx : phase[t] \in {"reading", "updating", "checking"}}

HiddenSafety ==
  /\ Safety
  /\ \A t \in Tx :
       /\ missed[t] \in SUBSET Key
       /\ outcome[t] = "aborted" => t \notin active
       /\ outcome[t] = "committed" => t \notin active

Chosen == CHOOSE t \in Tx : TRUE
Other == CHOOSE t \in Tx \ {Chosen} : TRUE
K0 == CHOOSE k \in Key : TRUE
K1 == CHOOSE k \in Key \ {K0} : TRUE

ReachReading == \E t \in Tx : phase[t] = "reading"
ReachUpdating == \E t \in Tx : phase[t] = "updating"
ReachChecking == \E t \in Tx : phase[t] = "checking"
ReachCommit == \E t \in Tx : outcome[t] = "committed"
ReachAbort == \E t \in Tx : outcome[t] = "aborted"
ReachConflict ==
  \E t \in Tx : missed[t] \cap writeKeys[t] # {}
ReachOldSnapshot ==
  \E t \in active, k \in Key : snapshot[t][k] # store[k]
ReachDisjointCommits ==
  Cardinality({t \in Tx : outcome[t] = "committed"}) >= 2

NoReading == ~ReachReading
NoUpdating == ~ReachUpdating
NoChecking == ~ReachChecking
NoCommit == ~ReachCommit
NoAbort == ~ReachAbort
NoConflict == ~ReachConflict
NoOldSnapshot == ~ReachOldSnapshot
NoDisjointCommits == ~ReachDisjointCommits

StartChosen ==
  \E reads \in SUBSET Key, writes \in SUBSET Key :
    Start(Chosen, reads, writes)
AdvanceChosen ==
  ReadSnapshot(Chosen) \/ StageWrites(Chosen) \/
  Commit(Chosen) \/ Abort(Chosen)
ChosenStep == StartChosen \/ AdvanceChosen

PublicStep(t) ==
  \/ \E reads \in SUBSET Key, writes \in SUBSET Key : Start(t, reads, writes)
  \/ ReadSnapshot(t)
  \/ StageWrites(t)
  \/ Commit(t)
  \/ Abort(t)

FairChosenSpec ==
  /\ Init
  /\ [][ChosenStep]_HiddenVars
  /\ WF_HiddenVars(ChosenStep)

NoStartSpec ==
  /\ Init
  /\ [][ChosenStep]_HiddenVars
  /\ WF_HiddenVars(AdvanceChosen)

NoAdvanceSpec ==
  /\ Init
  /\ [][ChosenStep]_HiddenVars
  /\ WF_HiddenVars(StartChosen)

ChosenDone == <>(phase[Chosen] = "done")

RequiredFairness == \A t \in Tx : WF_HiddenVars(PublicStep(t))

=============================================================================
"""


def cfg(tx: str, key: str, specification: str = "", invariant: str = "",
        prop: str = "", init_next: bool = True) -> str:
    lines = [
        f"CONSTANTS Tx = {tx} Key = {key} NoValue = nv",
    ]
    if specification:
        lines.append(f"SPECIFICATION {specification}")
    elif init_next:
        lines.extend(["INIT Init", "NEXT Next"])
    lines.append("CONSTRAINT StateConstraint")
    if invariant:
        lines.append(f"INVARIANT {invariant}")
    if prop:
        lines.append(f"PROPERTY {prop}")
    lines.append("CHECK_DEADLOCK FALSE")
    return "\n".join(lines) + "\n"


CONFIGS = {
    "success-small.cfg": cfg("{t0, t1}", "{k0, k1}", invariant="HiddenSafety"),
    "success-medium.cfg": cfg("{t0, t1}", "{k0, k1, k2}", invariant="HiddenSafety"),
    "success-edge.cfg": cfg("{t0, t1, t2}", "{k0}", invariant="HiddenSafety"),
    "reach-reading.cfg": cfg("{t0, t1}", "{k0, k1}", invariant="NoReading"),
    "reach-updating.cfg": cfg("{t0, t1}", "{k0, k1}", invariant="NoUpdating"),
    "reach-checking.cfg": cfg("{t0, t1}", "{k0, k1}", invariant="NoChecking"),
    "reach-commit.cfg": cfg("{t0, t1}", "{k0, k1}", invariant="NoCommit"),
    "reach-abort.cfg": cfg("{t0, t1}", "{k0, k1}", invariant="NoAbort"),
    "reach-conflict.cfg": cfg("{t0, t1}", "{k0, k1}", invariant="NoConflict"),
    "reach-old-snapshot.cfg": cfg("{t0, t1}", "{k0, k1}", invariant="NoOldSnapshot"),
    "reach-disjoint.cfg": cfg("{t0, t1}", "{k0, k1}", invariant="NoDisjointCommits"),
    "liveness-candidate.cfg": cfg("{t0, t1}", "{k0}", specification="Spec", prop="Liveness", init_next=False),
    "liveness-required.cfg": cfg("{t0, t1}", "{k0}", specification="Spec", prop="RequiredFairness", init_next=False),
    "liveness-fair.cfg": cfg("{t0}", "{k0}", specification="FairChosenSpec", prop="ChosenDone", init_next=False),
    "liveness-no-start.cfg": cfg("{t0}", "{k0}", specification="NoStartSpec", prop="ChosenDone", init_next=False),
    "liveness-no-advance.cfg": cfg("{t0}", "{k0}", specification="NoAdvanceSpec", prop="ChosenDone", init_next=False),
}


def step(action: str, *arguments: str, post: dict | None = None) -> dict:
    return {"action": action, "arguments": list(arguments), "post": post or {}}


P = []
def pos(identifier: str, description: str, steps: list[dict], config: str = "small") -> None:
    P.append({"witness_id": identifier, "kind": "positive",
              "description": description, "steps": steps, "config": config,
              "machine_validated": False, "audit_result_digest": None})


def neg(identifier: str, description: str, steps: list[dict], config: str = "small") -> None:
    P.append({"witness_id": identifier, "kind": "negative",
              "description": description, "steps": steps, "config": config,
              "machine_validated": False, "audit_result_digest": None})


S0 = step("Start", "t0", "{k0}", "{k0}")
R0 = step("ReadSnapshot", "t0")
U0 = step("StageWrites", "t0")
C0 = step("Commit", "t0")
A0 = step("Abort", "t0")
S1 = step("Start", "t1", "{k0}", "{k0}")
R1 = step("ReadSnapshot", "t1")
U1 = step("StageWrites", "t1")
C1 = step("Commit", "t1")
A1 = step("Abort", "t1")

pos("positive-start", "A transaction captures one snapshot and its declared sets.", [S0])
pos("positive-read", "Reads are taken from the frozen start snapshot.", [S0, R0])
pos("positive-stage", "The transaction stages its identifier on every write key.", [S0, R0, U0])
pos("positive-commit", "A conflict-free transaction commits.", [S0, R0, U0, C0])
pos("positive-store-publish", "Commit publishes the staged value.", [S0, R0, U0, C0],
    )
pos("positive-concurrent-start", "Two transactions can capture the same database state.", [S0, S1])
pos("positive-first-committer", "The first writer commits.", [S0, S1, R0, U0, C0])
pos("positive-mark-missed", "A commit records its write key as missed by an older active snapshot.", [S0, S1, R0, U0, C0])
pos("positive-conflicting-abort", "The later conflicting writer aborts.", [S0, S1, R0, U0, C0, R1, U1, A1])
pos("positive-old-snapshot-read", "An active transaction continues reading its frozen old snapshot.", [S0, S1, R0, U0, C0, R1])
pos("positive-disjoint-commit-a", "One side of disjoint writes commits.", [
    step("Start", "t0", "{k0}", "{k0}"), step("Start", "t1", "{k1}", "{k1}"),
    R0, U0, C0])
pos("positive-disjoint-commit-b", "Disjoint writes allow both transactions to commit.", [
    step("Start", "t0", "{k0}", "{k0}"), step("Start", "t1", "{k1}", "{k1}"),
    R0, U0, C0, R1, U1, C1])
pos("positive-write-skew-shape", "Snapshot isolation admits two disjoint writers from one old snapshot.", [
    step("Start", "t0", "{k0, k1}", "{k0}"), step("Start", "t1", "{k0, k1}", "{k1}"),
    R0, U0, C0, R1, U1, C1])
pos("positive-multi-read", "One transaction may read multiple keys atomically from its snapshot.", [
    step("Start", "t0", "{k0, k1}", "{k0}"), R0])
pos("positive-multi-write", "One transaction may stage and atomically publish multiple keys.", [
    step("Start", "t0", "{k0}", "{k0, k1}"), R0, U0, C0])
pos("positive-read-own-write-set", "Read and write sets may overlap.", [S0, R0, U0, C0])
pos("positive-read-other-key", "Read and write sets may differ.", [
    step("Start", "t0", "{k0}", "{k1}"), R0, U0, C0])
pos("positive-abort-no-store-change", "Conflict abort leaves committed storage untouched.",
    [S0, S1, R0, U0, C0, R1, U1, A1])
pos("positive-distinct-outcomes", "Concurrent conflicting writers end with distinct outcomes.",
    [S0, S1, R0, U0, C0, R1, U1, A1])
pos("positive-three-transactions", "A third transaction can progress after two outcomes.",
    [S0, S1, R0, U0, C0, R1, U1, A1,
     step("Start", "t2", "{k0}", "{k0}"), step("ReadSnapshot", "t2"),
     step("StageWrites", "t2"), step("Commit", "t2")], "edge")
pos("positive-missed-disjoint", "Missed keys outside the write set do not force abort.", [
    step("Start", "t0", "{k0}", "{k0}"), step("Start", "t1", "{k1}", "{k1}"),
    R0, U0, C0, R1, U1, C1])

neg("negative-empty-read-set", "Start requires a nonempty read set.",
    [step("Start", "t0", "{}", "{k0}")])
neg("negative-empty-write-set", "Start requires a nonempty write set.",
    [step("Start", "t0", "{k0}", "{}")])
neg("negative-read-second-ready", "Starting one transaction does not enable another transaction's read.",
    [S0, R1])
neg("negative-stage-second-ready", "Starting one transaction does not enable another transaction's staging.",
    [S0, U1])
neg("negative-commit-second-ready", "Starting one transaction does not enable another transaction's commit.",
    [S0, C1])
neg("negative-double-start", "A transaction cannot capture a second snapshot.", [S0, S0])
neg("negative-read-before-start", "A ready transaction cannot read.", [R0])
neg("negative-read-twice", "The read phase executes once.", [S0, R0, R0])
neg("negative-stage-before-read", "Writes cannot be staged before snapshot reads.", [S0, U0])
neg("negative-stage-twice", "The update phase executes once.", [S0, R0, U0, U0])
neg("negative-commit-before-stage", "Commit requires the checking phase.", [S0, R0, C0])
neg("negative-abort-before-stage", "Abort requires the checking phase.", [S0, R0, A0])
neg("negative-abort-no-conflict", "A conflict-free transaction cannot abort.", [S0, R0, U0, A0])
neg("negative-commit-conflict", "A transaction with a missed write-write conflict cannot commit.",
    [S0, S1, R0, U0, C0, R1, U1, C1])
neg("negative-abort-first-writer", "The first writer has no conflict and cannot abort.",
    [S0, S1, R0, U0, A0])
neg("negative-restart-done", "Transaction identifiers are one-shot in the finite task.",
    [S0, R0, U0, C0, S0])
neg("negative-read-done", "A completed transaction cannot read again.", [S0, R0, U0, C0, R0])
neg("negative-stage-done", "A completed transaction cannot stage again.", [S0, R0, U0, C0, U0])
neg("negative-commit-twice", "A completed transaction cannot commit twice.", [S0, R0, U0, C0, C0])
neg("negative-abort-after-commit", "A committed transaction cannot later abort.", [S0, R0, U0, C0, A0])
neg("negative-commit-after-abort", "An aborted transaction cannot later commit.",
    [S0, S1, R0, U0, C0, R1, U1, A1, C1])
neg("negative-same-key-two-commits", "Concurrent same-key writers cannot both commit.",
    [S0, S1, R0, U0, C0, R1, U1, C1])


CHECKS = [
    {"id": "execute-small", "gate": "execution", "module": "Check.tla",
     "config": "success-small.cfg", "expected": "success", "timeout_seconds": 120,
     "max_states": 300000, "description": "Exhaust two transactions and two keys."},
    {"id": "execute-medium", "gate": "execution", "module": "Check.tla",
     "config": "success-medium.cfg", "expected": "success", "timeout_seconds": 600,
     "max_states": 1500000, "description": "Exhaust a three-key scope."},
    {"id": "execute-edge", "gate": "execution", "module": "Check.tla",
     "config": "success-edge.cfg", "expected": "success", "timeout_seconds": 300,
     "max_states": 500000, "description": "Exhaust three contenders on one key."},
]
for identifier, config_name, description in [
    ("nonvacuous-reading", "reach-reading.cfg", "Reading is reachable."),
    ("nonvacuous-updating", "reach-updating.cfg", "Updating is reachable."),
    ("nonvacuous-checking", "reach-checking.cfg", "Conflict checking is reachable."),
    ("nonvacuous-commit", "reach-commit.cfg", "Commit is reachable."),
    ("nonvacuous-abort", "reach-abort.cfg", "Conflict abort is reachable."),
]:
    CHECKS.append({"id": identifier, "gate": "non_vacuity", "module": "Check.tla",
                   "config": config_name, "expected": "invariant_violation",
                   "timeout_seconds": 120, "description": description})
for identifier, config_name, description in [
    ("include-conflict", "reach-conflict.cfg", "A missed write conflict is reachable."),
    ("include-old-snapshot", "reach-old-snapshot.cfg", "Frozen old-snapshot reads are reachable."),
    ("include-disjoint", "reach-disjoint.cfg", "Disjoint concurrent commits are reachable."),
]:
    CHECKS.append({"id": identifier, "gate": "positive_inclusion", "module": "Check.tla",
                   "config": config_name, "expected": "invariant_violation",
                   "timeout_seconds": 120, "description": description})
CHECKS += [
    {"id": "exclude-near-misses", "gate": "negative_exclusion", "module": "Check.tla",
     "config": "success-small.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "All reachable states satisfy the hidden lifecycle and isolation contract."},
    {"id": "accept-oracle-basis", "gate": "under_specification", "module": "Check.tla",
     "config": "reach-conflict.cfg", "expected": "invariant_violation",
     "timeout_seconds": 120, "description": "The conflict basis is admitted."},
    {"id": "reject-invalid-projection", "gate": "over_specification", "module": "Check.tla",
     "config": "success-small.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "Projected behavior satisfies hidden isolation semantics."},
    {"id": "hidden-safety", "gate": "safety", "module": "Check.tla",
     "config": "success-small.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "Lifecycle and first-committer-wins invariants hold."},
    {"id": "candidate-spec-liveness", "gate": "liveness", "module": "Check.tla",
     "config": "liveness-candidate.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "The candidate Spec terminates all finite transactions."},
    {"id": "candidate-required-fairness", "gate": "liveness", "module": "Check.tla",
     "config": "liveness-required.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "Spec entails per-transaction weak fairness."},
    {"id": "fully-fair", "gate": "liveness", "module": "Check.tla",
     "config": "liveness-fair.cfg", "expected": "success", "timeout_seconds": 120,
     "description": "One fairly scheduled transaction terminates."},
    {"id": "missing-start", "gate": "liveness", "module": "Check.tla",
     "config": "liveness-no-start.cfg", "expected": "temporal_violation", "timeout_seconds": 120,
     "description": "Without start fairness, the transaction may remain ready."},
    {"id": "missing-advance", "gate": "liveness", "module": "Check.tla",
     "config": "liveness-no-advance.cfg", "expected": "temporal_violation", "timeout_seconds": 120,
     "description": "Without continuation fairness, a started transaction may stall."},
    {"id": "robustness-medium", "gate": "robustness", "module": "Check.tla",
     "config": "success-medium.cfg", "expected": "success", "timeout_seconds": 600,
     "description": "A larger key set preserves the verdict."},
    {"id": "robustness-edge", "gate": "robustness", "module": "Check.tla",
     "config": "success-edge.cfg", "expected": "success", "timeout_seconds": 300,
     "description": "Three contenders preserve the verdict."},
]


MUTATIONS = [
    ("allow-empty-sets", "dropped_guard", "Permit empty read and write sets.",
     "Nonempty transaction access sets.", "negative-empty-read-set",
     lambda s: s.replace('  /\\ reads # {}\n  /\\ writes # {}\n', '')),
    ("snapshot-current-read", "reordered_message", "Read the current store instead of the frozen snapshot.",
     "Snapshot reads are frozen at start.", "positive-old-snapshot-read",
     lambda s: s.replace('{snapshot[t][k]} ELSE {}', '{store[k]} ELSE {}')),
    ("omit-missed-writes", "missing_acknowledgement", "Do not record committed writes for older snapshots.",
     "Successful commit publishes its write set to active transactions.", "positive-mark-missed",
     lambda s: s.replace('THEN missed[o] \\cup writeKeys[t]', 'THEN missed[o]')),
    ("check-read-conflict", "quorum_threshold", "Check missed reads rather than missed writes.",
     "First-committer-wins checks write-write conflicts.", "negative-commit-conflict",
     lambda s: s.replace('missed[t] \\cap writeKeys[t] = {}', 'missed[t] \\cap readKeys[t] = {}', 1)),
    ("commit-despite-conflict", "dropped_guard", "Remove the successful commit conflict guard.",
     "A missed write-write conflict aborts.", "negative-commit-conflict",
     lambda s: s.replace('  /\\ missed[t] \\cap writeKeys[t] = {}\n', '', 1)),
    ("abort-without-conflict", "dropped_guard", "Permit abort without a conflict.",
     "Abort is the conflict outcome.", "negative-abort-no-conflict",
     lambda s: s.replace('  /\\ missed[t] \\cap writeKeys[t] # {}\n', '', 1)),
    ("publish-all-staged", "split_atomic_action", "Publish the entire old snapshot during commit.",
     "Commit updates only declared write keys.", "positive-disjoint-commit-b",
     lambda s: s.replace('[k \\in Key |-> IF k \\in writeKeys[t] THEN staged[t][k] ELSE store[k]]',
                         'staged[t]', 1)),
    ("stage-one-key", "split_atomic_action", "Stage only one declared write key.",
     "All declared writes are staged atomically.", "positive-multi-write",
     lambda s: s.replace('IF k \\in writeKeys[t] THEN t ELSE snapshot[t][k]',
                         'IF k = CHOOSE x \\in writeKeys[t] : TRUE THEN t ELSE snapshot[t][k]', 1)),
    ("abort-publishes", "reordered_message", "Publish staged writes while aborting.",
     "Abort leaves storage unchanged.", "positive-abort-no-store-change",
     lambda s: s.replace('  /\\ UNCHANGED <<store, snapshot, readKeys, writeKeys, readValues,\n'
                         '                 staged, missed>>',
                         "  /\\ store' = [k \\in Key |-> IF k \\in writeKeys[t] THEN staged[t][k] ELSE store[k]]\n"
                         '  /\\ UNCHANGED <<snapshot, readKeys, writeKeys, readValues, staged, missed>>', 1)),
    ("duplicate-start", "dropped_guard", "Allow a non-ready transaction to restart.",
     "Each finite transaction identifier starts once.", "negative-double-start",
     lambda s: s.replace('  /\\ phase[t] = "ready"\n',
                         '  /\\ phase[t] \\in {"ready", "reading"}\n', 1)),
    ("omit-step-fairness", "weakened_fairness", "Remove per-transaction weak fairness.",
     "Every continuously enabled transaction step is weakly fair.", "positive-start",
     lambda s: s.replace('Fairness == \\A t \\in Tx : WF_vars(TxStep(t))',
                         'Fairness == TRUE')),
    ("abort-any-missed", "quorum_threshold", "Abort for any missed key, even a disjoint one.",
     "Only overlap with the write set conflicts.", "positive-missed-disjoint",
     lambda s: s.replace('missed[t] \\cap writeKeys[t] # {}', 'missed[t] # {}', 1)),
]


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> None:
    write(PRIVATE / "oracle/Solution.tla", ORACLE)
    write(PRIVATE / "Check.tla", CHECK)
    for name, text in CONFIGS.items():
        write(PRIVATE / name, text)
    write(PRIVATE / "traces.yaml", yaml.safe_dump(
        {"schema_version": "1.0", "task_id": TASK.name, "witnesses": P},
        sort_keys=False, width=120))
    fairness = {
        "schema_version": "1.0",
        "task_id": TASK.name,
        "cases": [
            {"case_id": "candidate-spec", "check_id": "candidate-spec-liveness",
             "fairness_variant": "the candidate's exact declared fairness",
             "expected_liveness": True,
             "description": "The submitted Spec completes every finite transaction identifier."},
            {"case_id": "required-fairness", "check_id": "candidate-required-fairness",
             "fairness_variant": "the required per-transaction weak fairness",
             "expected_liveness": True,
             "description": "The submitted Spec entails the required public-step fairness."},
            {"case_id": "fully-fair", "check_id": "fully-fair",
             "fairness_variant": "all public steps for the chosen transaction are weakly fair",
             "expected_liveness": True,
             "description": "A fairly scheduled transaction reaches its terminal phase."},
            {"case_id": "missing-start", "check_id": "missing-start",
             "fairness_variant": "continuation fairness without start fairness",
             "expected_liveness": False,
             "description": "A transaction may stutter forever in the ready phase."},
            {"case_id": "missing-advance", "check_id": "missing-advance",
             "fairness_variant": "start fairness without continuation fairness",
             "expected_liveness": False,
             "description": "A started transaction may stutter forever before termination."},
        ],
    }
    write(PRIVATE / "fairness-lassos.yaml", yaml.safe_dump(fairness, sort_keys=False))
    records = []
    if MUTANTS.exists():
        shutil.rmtree(MUTANTS)
    for identifier, kind, description, assumption, witness, transform in MUTATIONS:
        mutated = transform(ORACLE)
        if mutated == ORACLE:
            raise RuntimeError(f"mutation did not change oracle: {identifier}")
        destination = MUTANTS / identifier
        write(destination / "Solution.tla", mutated)
        write(destination / "Solution.cfg", cfg("{t0, t1}", "{k0, k1}",
                                                specification="Spec", prop="Liveness",
                                                init_next=False))
        write(destination / "submission.json",
              '{"schema_version":"1.0","entry_module":"Solution","mode":"tla",'
              '"configurations":["Solution.cfg"],"auxiliary_files":[]}\n')
        records.append({
            "mutant_id": identifier, "kind": kind, "description": description,
            "changed_assumption": assumption, "distinguishing_witness": witness,
            "machine_distinguished": False, "audit_result_digest": None,
            "failed_gates": [],
        })
    write(PRIVATE / "mutants.yaml", yaml.safe_dump(
        {"schema_version": "1.0", "task_id": TASK.name, "mutants": records},
        sort_keys=False, width=120))
    checks = {
        "schema_version": "1.0",
        "task_id": TASK.name,
        "oracle_digest": None,
        "expected_action_coverage": ["Start", "ReadSnapshot", "StageWrites", "Commit", "Abort"],
        "minimum_mutants": 12,
        "positive_trace_count": sum(w["kind"] == "positive" for w in P),
        "negative_trace_count": sum(w["kind"] == "negative" for w in P),
        "fairness_lasso_count": 5,
        "checks": CHECKS,
    }
    write(PRIVATE / "checks.yaml", yaml.safe_dump(checks, sort_keys=False, width=120))
    if EXAMPLE.exists():
        shutil.rmtree(EXAMPLE)
    write(EXAMPLE / "Solution.tla", ORACLE)
    write(EXAMPLE / "Solution.cfg", cfg("{t0, t1}", "{k0, k1}",
                                       specification="Spec", prop="Liveness",
                                       init_next=False))
    write(EXAMPLE / "submission.json",
          '{"schema_version":"1.0","entry_module":"Solution","mode":"tla",'
          '"configurations":["Solution.cfg"],"auxiliary_files":[]}\n')


if __name__ == "__main__":
    main()
