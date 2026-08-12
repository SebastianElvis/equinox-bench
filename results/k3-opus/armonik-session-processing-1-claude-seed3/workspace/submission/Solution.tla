-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Session lifecycle coordination in a distributed task-graph scheduler.   *)
(*                                                                         *)
(* Every session identifier is mapped to exactly one lifecycle state.      *)
(* A lifecycle operation atomically moves a nonempty set of sessions from  *)
(* the states it accepts into its target state, leaving every other        *)
(* session entry unchanged.  There are no messages: an operation abstracts *)
(* the coordination over the tasks and objects a session contains.         *)
(*                                                                         *)
(*   O16 unknown   O13 opened   O14 paused   O10 aborted                   *)
(*   O11 closed    O15 purged   O12 deleted                                *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANT Session

(***************************************************************************)
(* Session identifiers form a denumerable set.  The supplied finite        *)
(* evaluation overrides IsDenumerableSet with IsFiniteSet.                 *)
(***************************************************************************)
IsDenumerableSet(S) ==
    \E f \in [S -> Nat] : \A m, n \in S : (f[m] = f[n]) => (m = n)

SP1Assumptions == IsDenumerableSet(Session)

ASSUME SP1Assumptions

(***************************************************************************)
(* The seven lifecycle states.                                             *)
(***************************************************************************)
O16 == "unknown"
O13 == "opened"
O14 == "paused"
O10 == "aborted"
O11 == "closed"
O15 == "purged"
O12 == "deleted"

O17 == {O16, O13, O14, O10, O11, O15, O12}

VARIABLE V1

vars == <<V1>>

(***************************************************************************)
(* The sessions currently in each lifecycle state.                         *)
(***************************************************************************)
O19 == {x \in Session : V1[x] = O16}
O5  == {x \in Session : V1[x] = O13}
O6  == {x \in Session : V1[x] = O14}
O1  == {x \in Session : V1[x] = O10}
O2  == {x \in Session : V1[x] = O11}
O9  == {x \in Session : V1[x] = O15}
O3  == {x \in Session : V1[x] = O12}

O18 == V1 \in [Session -> O17]

Init == V1 = [x \in Session |-> O16]

(***************************************************************************)
(* Auxiliary: the state map after moving every session of S to state st.   *)
(***************************************************************************)
SetLifecycle(S, st) == [x \in Session |-> IF x \in S THEN st ELSE V1[x]]

(***************************************************************************)
(* Lifecycle operations.  Each one is enabled for a nonempty set S of      *)
(* sessions that all sit in a state the operation accepts.                 *)
(***************************************************************************)
A4(S) ==                                          \* open
    /\ S # {}
    /\ S \subseteq O19
    /\ V1' = SetLifecycle(S, O13)

A5(S) ==                                          \* pause
    /\ S # {}
    /\ S \subseteq O5
    /\ V1' = SetLifecycle(S, O14)

A7(S) ==                                          \* resume
    /\ S # {}
    /\ S \subseteq O6
    /\ V1' = SetLifecycle(S, O13)

A1(S) ==                                          \* abort
    /\ S # {}
    /\ S \subseteq (O5 \cup O6)
    /\ V1' = SetLifecycle(S, O10)

A2(S) ==                                          \* close
    /\ S # {}
    /\ S \subseteq (O5 \cup O6 \cup O1)
    /\ V1' = SetLifecycle(S, O11)

A6(S) ==                                          \* purge
    /\ S # {}
    /\ S \subseteq O2
    /\ V1' = SetLifecycle(S, O15)

A3(S) ==                                          \* delete
    /\ S # {}
    /\ S \subseteq O9
    /\ V1' = SetLifecycle(S, O12)

A8 == UNCHANGED vars

Next ==
    \/ \E S \in SUBSET Session :
         \/ A4(S)
         \/ A5(S)
         \/ A7(S)
         \/ A1(S)
         \/ A2(S)
         \/ A6(S)
         \/ A3(S)
    \/ A8

(***************************************************************************)
(* Every session that is paused is eventually resumed, unless it leaves    *)
(* the paused state by being aborted or closed.  No other operation is     *)
(* required to happen.                                                     *)
(***************************************************************************)
O4 == \A x \in Session : WF_vars(A7({x}))

Spec == Init /\ [][Next]_vars /\ O4

(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)
O8 == [][\A x \in Session : (V1[x] = O12) => (V1'[x] = O12)]_vars

O7 == \A x \in Session : (V1[x] = O14) ~> (V1[x] \in {O13, O10, O11})

=================================================================================
