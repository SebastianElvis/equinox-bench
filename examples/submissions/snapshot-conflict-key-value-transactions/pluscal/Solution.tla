------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, TLC

\* SPDX-License-Identifier: BSD-2-Clause
\*
\* This genuine PlusCal adaptation is derived from the pinned KVsnap artifact:
\* https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/KeyValueStore/KVsnap.tla
\*
\* It has intentionally not been translated in this source milestone.

CONSTANTS Tx, Key, NoValue

ASSUME /\ Tx # {}
       /\ Key # {}
       /\ NoValue \notin Tx

DBValue == Tx \cup {NoValue}
StoreType == [Key -> DBValue]
Phase == {"ready", "reading", "updating", "checking", "done"}
Outcome == {"none", "committed", "aborted"}
ReadMap == [Key -> SUBSET DBValue]

EmptyStore == [k \in Key |-> NoValue]
EmptyReadMap == [k \in Key |-> {}]

(* --algorithm SnapshotConflictTransactions {
variables
  store = EmptyStore,
  active = {},
  phase = [t \in Tx |-> "ready"],
  snapshot = [t \in Tx |-> EmptyStore],
  readKeys = [t \in Tx |-> {}],
  writeKeys = [t \in Tx |-> {}],
  readValues = [t \in Tx |-> EmptyReadMap],
  staged = [t \in Tx |-> EmptyStore],
  missed = [t \in Tx |-> {}],
  outcome = [t \in Tx |-> "none"];

fair process (Transaction \in Tx) {
PCStart:
  while (TRUE) {
    await phase[self] = "ready";
    with (reads \in SUBSET Key \ {{}};
          writes \in SUBSET Key \ {{}}) {
      active := active \cup {self};
      phase[self] := "reading";
      snapshot[self] := store;
      readKeys[self] := reads;
      writeKeys[self] := writes;
      readValues[self] := EmptyReadMap;
      staged[self] := store;
      missed[self] := {};
      outcome[self] := "none";
    };

PCReadSnapshot:
    readValues[self] :=
      [k \in Key |->
        IF k \in readKeys[self] THEN {snapshot[self][k]} ELSE {}];
    phase[self] := "updating";

PCStageWrites:
    staged[self] :=
      [k \in Key |->
        IF k \in writeKeys[self] THEN self ELSE snapshot[self][k]];
    phase[self] := "checking";
    goto PCFinish;

PCFinish:
    either {
      await missed[self] \cap writeKeys[self] = {};
      store :=
        [k \in Key |->
          IF k \in writeKeys[self] THEN staged[self][k] ELSE store[k]];
      active := active \ {self};
      missed :=
        [other \in Tx |->
          IF other \in active \ {self}
            THEN missed[other] \cup writeKeys[self]
            ELSE missed[other]];
      phase[self] := "done";
      outcome[self] := "committed";
    } or {
      await missed[self] \cap writeKeys[self] # {};
      active := active \ {self};
      phase[self] := "done";
      outcome[self] := "aborted";
    };
    goto PCStart;
  };
}
} *)
\* BEGIN TRANSLATION (chksum(pcal) = "1dc40a48" /\ chksum(tla) = "3b4fe6d7")
VARIABLES store, active, phase, snapshot, readKeys, writeKeys, readValues, 
          staged, missed, outcome, pc

vars == << store, active, phase, snapshot, readKeys, writeKeys, readValues, 
           staged, missed, outcome, pc >>

ProcSet == (Tx)

Init == (* Global variables *)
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
        /\ pc = [self \in ProcSet |-> "PCStart"]

PCStart(self) == /\ pc[self] = "PCStart"
                 /\ phase[self] = "ready"
                 /\ \E reads \in SUBSET Key \ {{}}:
                      \E writes \in SUBSET Key \ {{}}:
                        /\ active' = (active \cup {self})
                        /\ phase' = [phase EXCEPT ![self] = "reading"]
                        /\ snapshot' = [snapshot EXCEPT ![self] = store]
                        /\ readKeys' = [readKeys EXCEPT ![self] = reads]
                        /\ writeKeys' = [writeKeys EXCEPT ![self] = writes]
                        /\ readValues' = [readValues EXCEPT ![self] = EmptyReadMap]
                        /\ staged' = [staged EXCEPT ![self] = store]
                        /\ missed' = [missed EXCEPT ![self] = {}]
                        /\ outcome' = [outcome EXCEPT ![self] = "none"]
                 /\ pc' = [pc EXCEPT ![self] = "PCReadSnapshot"]
                 /\ store' = store

PCReadSnapshot(self) == /\ pc[self] = "PCReadSnapshot"
                        /\ readValues' = [readValues EXCEPT ![self] = [k \in Key |->
                                                                        IF k \in readKeys[self] THEN {snapshot[self][k]} ELSE {}]]
                        /\ phase' = [phase EXCEPT ![self] = "updating"]
                        /\ pc' = [pc EXCEPT ![self] = "PCStageWrites"]
                        /\ UNCHANGED << store, active, snapshot, readKeys, 
                                        writeKeys, staged, missed, outcome >>

PCStageWrites(self) == /\ pc[self] = "PCStageWrites"
                       /\ staged' = [staged EXCEPT ![self] = [k \in Key |->
                                                               IF k \in writeKeys[self] THEN self ELSE snapshot[self][k]]]
                       /\ phase' = [phase EXCEPT ![self] = "checking"]
                       /\ pc' = [pc EXCEPT ![self] = "PCFinish"]
                       /\ UNCHANGED << store, active, snapshot, readKeys, 
                                       writeKeys, readValues, missed, outcome >>

PCFinish(self) == /\ pc[self] = "PCFinish"
                  /\ \/ /\ missed[self] \cap writeKeys[self] = {}
                        /\ store' = [k \in Key |->
                                      IF k \in writeKeys[self] THEN staged[self][k] ELSE store[k]]
                        /\ active' = active \ {self}
                        /\ missed' = [other \in Tx |->
                                       IF other \in active' \ {self}
                                         THEN missed[other] \cup writeKeys[self]
                                         ELSE missed[other]]
                        /\ phase' = [phase EXCEPT ![self] = "done"]
                        /\ outcome' = [outcome EXCEPT ![self] = "committed"]
                     \/ /\ missed[self] \cap writeKeys[self] # {}
                        /\ active' = active \ {self}
                        /\ phase' = [phase EXCEPT ![self] = "done"]
                        /\ outcome' = [outcome EXCEPT ![self] = "aborted"]
                        /\ UNCHANGED <<store, missed>>
                  /\ pc' = [pc EXCEPT ![self] = "PCStart"]
                  /\ UNCHANGED << snapshot, readKeys, writeKeys, readValues, 
                                  staged >>

Transaction(self) == PCStart(self) \/ PCReadSnapshot(self)
                        \/ PCStageWrites(self) \/ PCFinish(self)

Next == (\E self \in Tx: Transaction(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Tx : WF_vars(Transaction(self))

\* END TRANSLATION 

\* The PlusCal translator inserts the generated variables, Init, four
\* PC-labelled actions, Transaction, Next, and Spec here. The wrappers below
\* constrain the nondeterministic Start choices and expose the benchmark's
\* exact five-action public API by partitioning PCFinish into Commit and Abort.

Vars == vars

Start(t, reads, writes) ==
  /\ t \in Tx
  /\ reads \in SUBSET Key
  /\ writes \in SUBSET Key
  /\ reads # {}
  /\ writes # {}
  /\ PCStart(t)
  /\ readKeys' = [readKeys EXCEPT ![t] = reads]
  /\ writeKeys' = [writeKeys EXCEPT ![t] = writes]

ReadSnapshot(t) == t \in Tx /\ PCReadSnapshot(t)

StageWrites(t) == t \in Tx /\ PCStageWrites(t)

Commit(t) ==
  /\ t \in Tx
  /\ PCFinish(t)
  /\ outcome'[t] = "committed"

Abort(t) ==
  /\ t \in Tx
  /\ PCFinish(t)
  /\ outcome'[t] = "aborted"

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

Liveness == <>(\A t \in Tx : phase[t] = "done")

StateConstraint == TRUE

Symmetry == Permutations(Tx) \cup Permutations(Key)

=============================================================================
