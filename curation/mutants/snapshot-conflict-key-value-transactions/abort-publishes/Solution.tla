------------------------------ MODULE Solution ------------------------------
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
  /\ store' = [k \in Key |-> IF k \in writeKeys[t] THEN staged[t][k] ELSE store[k]]
  /\ UNCHANGED <<snapshot, readKeys, writeKeys, readValues, staged, missed>>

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
