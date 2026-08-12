---------------------------- MODULE Solution ----------------------------
(* Session lifecycle coordination in a distributed task-graph scheduler.   *)
(* Each session moves through unknown -> opened -> paused -> ... -> deleted *)
(* purely as a local lifecycle choice; there are no explicit messages.      *)

EXTENDS FiniteSets

CONSTANTS
    Session,            \* a (denumerable, here finite) set of session ids
    IsDenumerableSet(_)  \* substituted by IsFiniteSet for the finite check

VARIABLES V1

vars == <<V1>>

\* -------------------------------------------------------------------------
\* Lifecycle state values.
\* -------------------------------------------------------------------------
O16 == "unknown"
O13 == "opened"
O14 == "paused"
O10 == "aborted"
O11 == "closed"
O15 == "purged"
O12 == "deleted"

\* The set of all seven lifecycle values.
O17 == {O16, O13, O14, O10, O11, O15, O12}

\* -------------------------------------------------------------------------
\* Assumptions.
\* -------------------------------------------------------------------------
SP1Assumptions == IsDenumerableSet(Session)
ASSUME SP1Assumptions

\* -------------------------------------------------------------------------
\* Derived sets: sessions currently in a given lifecycle state.
\* -------------------------------------------------------------------------
O19 == {s \in Session : V1[s] = O16}   \* unknown
O5  == {s \in Session : V1[s] = O13}   \* opened
O6  == {s \in Session : V1[s] = O14}   \* paused
O1  == {s \in Session : V1[s] = O10}   \* aborted
O2  == {s \in Session : V1[s] = O11}   \* closed
O9  == {s \in Session : V1[s] = O15}   \* purged
O3  == {s \in Session : V1[s] = O12}   \* deleted

\* -------------------------------------------------------------------------
\* Initial state: every session is unknown.
\* -------------------------------------------------------------------------
Init == V1 = [s \in Session |-> O16]

\* -------------------------------------------------------------------------
\* A single atomic transition that moves every session in the nonempty set S
\* out of one of the "From" states into "To", leaving all other sessions
\* untouched.
\* -------------------------------------------------------------------------
Step(S, From, To) ==
    /\ S \subseteq Session
    /\ S # {}
    /\ \A s \in S : V1[s] \in From
    /\ V1' = [s \in Session |-> IF s \in S THEN To ELSE V1[s]]

A4(S) == Step(S, {O16}, O13)               \* unknown        -> opened
A5(S) == Step(S, {O13}, O14)               \* opened         -> paused
A7(S) == Step(S, {O14}, O13)               \* paused         -> opened (resume)
A1(S) == Step(S, {O13, O14}, O10)          \* opened/paused  -> aborted
A2(S) == Step(S, {O13, O14, O10}, O11)     \* opened/paused/aborted -> closed
A6(S) == Step(S, {O11}, O15)               \* closed         -> purged
A3(S) == Step(S, {O15}, O12)               \* purged         -> deleted

A8 == UNCHANGED vars

Next ==
    \/ \E S \in (SUBSET Session) \ {{}} :
         \/ A4(S)
         \/ A5(S)
         \/ A7(S)
         \/ A1(S)
         \/ A2(S)
         \/ A6(S)
         \/ A3(S)
    \/ A8

\* Weak fairness on the singleton resume (paused -> opened) action, for
\* every session; no fairness is imposed on close, purge, delete or abort.
O4 == \A s \in Session : WF_vars(A7({s}))

Spec == Init /\ [][Next]_vars /\ O4

\* -------------------------------------------------------------------------
\* Properties.
\* -------------------------------------------------------------------------

\* Every session's state is always one of the seven lifecycle values.
O18 == V1 \in [Session -> O17]

\* Once a session is deleted, it stays deleted forever.
O8 == \A s \in Session : [](V1[s] = O12 => [](V1[s] = O12))

\* A paused session eventually becomes opened, aborted, or closed.
O7 == \A s \in Session : [](V1[s] = O14 => <>(V1[s] \in {O13, O10, O11}))

=============================================================================
