---------------------------- MODULE Solution ----------------------------
(* Session lifecycle coordination in a distributed task-graph scheduler.  *)

EXTENDS FiniteSets

CONSTANT Session
CONSTANT IsDenumerableSet(_)

VARIABLES V1

vars == V1

SP1Assumptions == IsDenumerableSet(Session)
ASSUME SP1Assumptions

\* -------------------------------------------------------------------
\* Lifecycle state values.
O16 == "unknown"
O13 == "opened"
O14 == "paused"
O10 == "aborted"
O11 == "closed"
O15 == "purged"
O12 == "deleted"

\* Set of all lifecycle state values.
O17 == {O16, O13, O14, O10, O11, O15, O12}

\* -------------------------------------------------------------------
\* Derived sets: sessions currently in a given lifecycle state.
O19 == {s \in Session : V1[s] = O16}   \* unknown
O5  == {s \in Session : V1[s] = O13}   \* opened
O6  == {s \in Session : V1[s] = O14}   \* paused
O1  == {s \in Session : V1[s] = O10}   \* aborted
O2  == {s \in Session : V1[s] = O11}   \* closed
O9  == {s \in Session : V1[s] = O15}   \* purged
O3  == {s \in Session : V1[s] = O12}   \* deleted

\* -------------------------------------------------------------------
Init == V1 = [s \in Session |-> O16]

A4(S) == /\ S # {}
         /\ S \subseteq O19
         /\ V1' = [x \in Session |-> IF x \in S THEN O13 ELSE V1[x]]

A5(S) == /\ S # {}
         /\ S \subseteq O5
         /\ V1' = [x \in Session |-> IF x \in S THEN O14 ELSE V1[x]]

A7(S) == /\ S # {}
         /\ S \subseteq O6
         /\ V1' = [x \in Session |-> IF x \in S THEN O13 ELSE V1[x]]

A1(S) == /\ S # {}
         /\ S \subseteq (O5 \cup O6)
         /\ V1' = [x \in Session |-> IF x \in S THEN O10 ELSE V1[x]]

A2(S) == /\ S # {}
         /\ S \subseteq (O5 \cup O6 \cup O1)
         /\ V1' = [x \in Session |-> IF x \in S THEN O11 ELSE V1[x]]

A6(S) == /\ S # {}
         /\ S \subseteq O2
         /\ V1' = [x \in Session |-> IF x \in S THEN O15 ELSE V1[x]]

A3(S) == /\ S # {}
         /\ S \subseteq O9
         /\ V1' = [x \in Session |-> IF x \in S THEN O12 ELSE V1[x]]

A8 == UNCHANGED vars

Next == (\E S \in SUBSET Session :
            \/ A4(S)
            \/ A5(S)
            \/ A7(S)
            \/ A1(S)
            \/ A2(S)
            \/ A6(S)
            \/ A3(S))
        \/ A8

\* Weakly fair resume (paused -> opened) for every singleton session.
O4 == \A s \in Session : WF_vars(A7({s}))

Spec == Init /\ [][Next]_vars /\ O4

\* -------------------------------------------------------------------
\* Properties.

\* Every state entry is one of the seven lifecycle values.
O18 == V1 \in [Session -> O17]

\* Deleted sessions remain deleted forever.
O8 == \A s \in Session : [](V1[s] = O12 => [](V1[s] = O12))

\* A paused session eventually becomes opened, aborted, or closed.
O7 == \A s \in Session : [](V1[s] = O14 => <>(V1[s] \in {O13, O10, O11}))

=============================================================================
