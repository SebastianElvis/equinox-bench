-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Session lifecycle coordination in a distributed task-graph scheduler.    *)
(*                                                                         *)
(* Every session identifier is mapped to exactly one lifecycle state.  A    *)
(* lifecycle operation atomically moves a nonempty set of sessions from a   *)
(* set of admissible source states to a single target state and leaves      *)
(* every other session untouched.  There are no explicit messages: a        *)
(* session action abstracts the coordination over all the tasks and objects *)
(* that the session contains.                                              *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

(***************************************************************************)
(* The denumerable set of session identifiers.  The finite evaluation       *)
(* configuration replaces IsDenumerableSet by IsFiniteSet.                  *)
(***************************************************************************)
CONSTANT Session

IsDenumerableSet(S) ==
    \E f \in [S -> Nat] : \A a, b \in S : (f[a] = f[b]) => (a = b)

SP1Assumptions == IsDenumerableSet(Session)

ASSUME SP1Assumptions

(***************************************************************************)
(* The lifecycle state of every session.                                    *)
(***************************************************************************)
VARIABLE V1

vars == << V1 >>

(***************************************************************************)
(* The seven lifecycle states.                                              *)
(*                                                                         *)
(*   O16  unknown   the session has never been opened                      *)
(*   O13  opened    the session accepts work                               *)
(*   O14  paused    the session is temporarily quiesced                    *)
(*   O10  aborted   the session was given up on                            *)
(*   O11  closed    the session finished its lifetime                      *)
(*   O15  purged    the session content was reclaimed                      *)
(*   O12  deleted   the session record is gone                             *)
(***************************************************************************)
O16 == "unknown"
O13 == "opened"
O14 == "paused"
O10 == "aborted"
O11 == "closed"
O15 == "purged"
O12 == "deleted"

(***************************************************************************)
(* Derived state sets.  O19 is the set of all lifecycle states; the         *)
(* remaining sets are the admissible source states of the lifecycle         *)
(* operations, and O17 collects the states that admit no further            *)
(* operation.                                                               *)
(***************************************************************************)
O19 == {O16, O13, O14, O10, O11, O15, O12}   \* every lifecycle state
O5  == {O16}                                  \* openable
O6  == {O13}                                  \* pausable
O1  == {O13, O14}                             \* abortable
O2  == {O13, O14, O10}                        \* closable
O9  == {O11}                                  \* purgeable
O3  == {O15}                                  \* deletable
O17 == {O12}                                  \* terminal

(***************************************************************************)
(* Type correctness: every entry of the state map is a lifecycle state.     *)
(***************************************************************************)
O18 == V1 \in [Session -> O19]

(***************************************************************************)
(* Initially every session is unknown.                                      *)
(***************************************************************************)
Init == V1 = [s \in Session |-> O16]

(***************************************************************************)
(* The lifecycle operations.  Each one moves the nonempty set S of          *)
(* sessions, all of which must currently be in an admissible source state,  *)
(* to a single target state, and preserves the entries outside S.           *)
(***************************************************************************)

\* open: unknown -> opened
A4(S) ==
    /\ S \subseteq Session
    /\ S # {}
    /\ \A s \in S : V1[s] \in O5
    /\ V1' = [s \in Session |-> IF s \in S THEN O13 ELSE V1[s]]

\* pause: opened -> paused
A5(S) ==
    /\ S \subseteq Session
    /\ S # {}
    /\ \A s \in S : V1[s] \in O6
    /\ V1' = [s \in Session |-> IF s \in S THEN O14 ELSE V1[s]]

\* resume: paused -> opened
A7(S) ==
    /\ S \subseteq Session
    /\ S # {}
    /\ \A s \in S : V1[s] = O14
    /\ V1' = [s \in Session |-> IF s \in S THEN O13 ELSE V1[s]]

\* abort: opened | paused -> aborted
A1(S) ==
    /\ S \subseteq Session
    /\ S # {}
    /\ \A s \in S : V1[s] \in O1
    /\ V1' = [s \in Session |-> IF s \in S THEN O10 ELSE V1[s]]

\* close: opened | paused | aborted -> closed
A2(S) ==
    /\ S \subseteq Session
    /\ S # {}
    /\ \A s \in S : V1[s] \in O2
    /\ V1' = [s \in Session |-> IF s \in S THEN O11 ELSE V1[s]]

\* purge: closed -> purged
A6(S) ==
    /\ S \subseteq Session
    /\ S # {}
    /\ \A s \in S : V1[s] \in O9
    /\ V1' = [s \in Session |-> IF s \in S THEN O15 ELSE V1[s]]

\* delete: purged -> deleted
A3(S) ==
    /\ S \subseteq Session
    /\ S # {}
    /\ \A s \in S : V1[s] \in O3
    /\ V1' = [s \in Session |-> IF s \in S THEN O12 ELSE V1[s]]

(***************************************************************************)
(* The explicit stuttering action.                                          *)
(***************************************************************************)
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
(* Every session may always resume on its own: the singleton resume action  *)
(* is weakly fair.  No fairness is required of close, purge, delete or      *)
(* abort.                                                                   *)
(***************************************************************************)
O4 == \A s \in Session : WF_vars(A7({s}))

Spec == Init /\ [][Next]_vars /\ O4

(***************************************************************************)
(* Properties.                                                              *)
(***************************************************************************)

\* A deleted session stays deleted.
O8 == [][\A s \in Session : (V1[s] = O12) => (V1'[s] = O12)]_vars

\* A paused session eventually becomes opened, aborted or closed.
O7 == \A s \in Session : (V1[s] = O14) ~> (V1[s] \in {O13, O10, O11})

=================================================================================
