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
(* A lifecycle operation moves the nonempty set S of sessions, all of which *)
(* must currently be in one of the states of From, to the state To, and     *)
(* preserves the entries outside S.                                         *)
(***************************************************************************)
Transition(S, From, To) ==
    /\ S \subseteq Session
    /\ S # {}
    /\ \A s \in S : V1[s] \in From
    /\ V1' = [s \in Session |-> IF s \in S THEN To ELSE V1[s]]

(***************************************************************************)
(* The lifecycle operations.                                                *)
(***************************************************************************)
A4(S) == Transition(S, O5, O13)          \* open:   unknown          -> opened
A5(S) == Transition(S, O6, O14)          \* pause:  opened           -> paused
A7(S) == Transition(S, {O14}, O13)       \* resume: paused           -> opened
A1(S) == Transition(S, O1, O10)          \* abort:  opened | paused  -> aborted
A2(S) == Transition(S, O2, O11)          \* close:  opened | paused | aborted
                                         \*                          -> closed
A6(S) == Transition(S, O9, O15)          \* purge:  closed           -> purged
A3(S) == Transition(S, O3, O12)          \* delete: purged           -> deleted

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
