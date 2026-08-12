--------------------------------- MODULE Solution ---------------------------------
(***************************************************************************)
(* Session lifecycle coordination in a distributed task-graph scheduler.   *)
(*                                                                         *)
(* A session moves through a fixed lifecycle:                              *)
(*                                                                         *)
(*     unknown -> opened <-> paused                                        *)
(*                  \        /                                             *)
(*                   -> aborted -> closed -> purged -> deleted             *)
(*                                                                         *)
(* (opened and paused may also be closed directly).  There are no          *)
(* messages: every action abstracts the coordination that a session        *)
(* performs over the tasks and objects it contains, and each operation     *)
(* atomically changes a nonempty set of sessions.                          *)
(*                                                                         *)
(* Obfuscated observable names used below:                                 *)
(*                                                                         *)
(*     lifecycle states   O16 unknown  O13 opened   O14 paused             *)
(*                        O10 aborted  O11 closed   O15 purged             *)
(*                        O12 deleted                                      *)
(*     O17  the set of the seven lifecycle states                          *)
(*     session sets      O19 unknown   O5  opened   O6  paused             *)
(*                       O1  aborted   O2  closed   O9  purged             *)
(*                       O3  deleted                                       *)
(*     O18  type invariant       O4  fairness condition                    *)
(*     O8   deleted is permanent O7  paused sessions make progress         *)
(*     A4 open   A5 pause   A7 resume  A1 abort                            *)
(*     A2 close  A6 purge   A3 delete  A8 stutter                          *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

(***************************************************************************)
(* Session is a denumerable set of session identifiers.  The finite        *)
(* evaluation configuration replaces this denumerability test by           *)
(* IsFiniteSet.                                                            *)
(***************************************************************************)
CONSTANT Session

IsDenumerableSet(S) ==
    \E f \in [Nat -> S] :
        /\ \A m, n \in Nat : f[m] = f[n] => m = n
        /\ \A x \in S : \E n \in Nat : f[n] = x

SP1Assumptions == IsDenumerableSet(Session)

ASSUME SP1Assumptions

-----------------------------------------------------------------------------
(***************************************************************************)
(* The lifecycle states.                                                   *)
(***************************************************************************)
O16 == "unknown"            \* the session is not known to the scheduler
O13 == "opened"             \* the session is open and running
O14 == "paused"             \* the session is temporarily suspended
O10 == "aborted"            \* the session was abandoned
O11 == "closed"             \* the session is finished, contents still held
O15 == "purged"             \* the contents of the session were released
O12 == "deleted"            \* the session record itself is gone

O17 == {O16, O13, O14, O10, O11, O15, O12}

-----------------------------------------------------------------------------
(***************************************************************************)
(* State.  V1 maps every session identifier to its lifecycle state.        *)
(***************************************************************************)
VARIABLE V1

vars == << V1 >>

O18 == V1 \in [Session -> O17]

(***************************************************************************)
(* The set of sessions currently in each lifecycle state.                  *)
(***************************************************************************)
O19 == {s \in Session : V1[s] = O16}
O5  == {s \in Session : V1[s] = O13}
O6  == {s \in Session : V1[s] = O14}
O1  == {s \in Session : V1[s] = O10}
O2  == {s \in Session : V1[s] = O11}
O9  == {s \in Session : V1[s] = O15}
O3  == {s \in Session : V1[s] = O12}

Init == V1 = [s \in Session |-> O16]

-----------------------------------------------------------------------------
(***************************************************************************)
(* Lifecycle operations.  Each takes a nonempty set S of sessions that are  *)
(* all in a suitable source state, moves exactly those sessions to the new  *)
(* state, and leaves every other entry of V1 unchanged.                     *)
(***************************************************************************)
SetTo(S, state) == V1' = [s \in Session |-> IF s \in S THEN state ELSE V1[s]]

(* Open unknown sessions. *)
A4(S) ==
    /\ S # {}
    /\ S \subseteq O19
    /\ SetTo(S, O13)

(* Pause opened sessions. *)
A5(S) ==
    /\ S # {}
    /\ S \subseteq O5
    /\ SetTo(S, O14)

(* Resume paused sessions. *)
A7(S) ==
    /\ S # {}
    /\ S \subseteq O6
    /\ SetTo(S, O13)

(* Abort opened or paused sessions. *)
A1(S) ==
    /\ S # {}
    /\ S \subseteq (O5 \cup O6)
    /\ SetTo(S, O10)

(* Close opened, paused or aborted sessions. *)
A2(S) ==
    /\ S # {}
    /\ S \subseteq (O5 \cup O6 \cup O1)
    /\ SetTo(S, O11)

(* Purge the contents of closed sessions. *)
A6(S) ==
    /\ S # {}
    /\ S \subseteq O2
    /\ SetTo(S, O15)

(* Delete purged sessions. *)
A3(S) ==
    /\ S # {}
    /\ S \subseteq O9
    /\ SetTo(S, O12)

(* Stutter. *)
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

-----------------------------------------------------------------------------
(***************************************************************************)
(* Only resuming is required to happen: a paused session may not stay       *)
(* paused forever.  Closing, purging, deleting and aborting are choices     *)
(* and carry no fairness.                                                   *)
(***************************************************************************)
O4 == \A s \in Session : WF_vars(A7({s}))

Spec == Init /\ [][Next]_vars /\ O4

-----------------------------------------------------------------------------
(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)

(* A deleted session stays deleted. *)
O8 == [][\A s \in Session : V1[s] = O12 => V1'[s] = O12]_vars

(* A paused session is eventually opened again, aborted or closed. *)
O7 == \A s \in Session : (V1[s] = O14) ~> (V1[s] \in {O13, O10, O11})

=============================================================================
