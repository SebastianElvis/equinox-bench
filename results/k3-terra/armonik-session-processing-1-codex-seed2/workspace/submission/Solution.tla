---------------- MODULE Solution ----------------
EXTENDS FiniteSets

CONSTANTS Session, IsDenumerableSet(_)

VARIABLE V1

vars == <<V1>>

O16 == "unknown"
O13 == "opened"
O14 == "paused"
O10 == "aborted"
O11 == "closed"
O15 == "purged"
O12 == "deleted"

O17 == {O16, O13, O14, O10, O11, O15, O12}

O19 == {s \in Session : V1[s] = O16}
O5 == {s \in Session : V1[s] = O13}
O6 == {s \in Session : V1[s] = O14}
O1 == {s \in Session : V1[s] = O10}
O2 == {s \in Session : V1[s] = O11}
O9 == {s \in Session : V1[s] = O15}
O3 == {s \in Session : V1[s] = O12}

SP1Assumptions == IsDenumerableSet(Session)

ASSUME SP1Assumptions

O18 == V1 \in [Session -> O17]

Init ==
    V1 = [s \in Session |-> O16]

A4(S) ==
    /\ S \subseteq O19
    /\ S # {}
    /\ V1' = [s \in Session |-> IF s \in S THEN O13 ELSE V1[s]]

A5(S) ==
    /\ S \subseteq O5
    /\ S # {}
    /\ V1' = [s \in Session |-> IF s \in S THEN O14 ELSE V1[s]]

A7(S) ==
    /\ S \subseteq O6
    /\ S # {}
    /\ V1' = [s \in Session |-> IF s \in S THEN O13 ELSE V1[s]]

A1(S) ==
    /\ S \subseteq (O5 \cup O6)
    /\ S # {}
    /\ V1' = [s \in Session |-> IF s \in S THEN O10 ELSE V1[s]]

A2(S) ==
    /\ S \subseteq (O5 \cup O6 \cup O1)
    /\ S # {}
    /\ V1' = [s \in Session |-> IF s \in S THEN O11 ELSE V1[s]]

A6(S) ==
    /\ S \subseteq O2
    /\ S # {}
    /\ V1' = [s \in Session |-> IF s \in S THEN O15 ELSE V1[s]]

A3(S) ==
    /\ S \subseteq O9
    /\ S # {}
    /\ V1' = [s \in Session |-> IF s \in S THEN O12 ELSE V1[s]]

A8 == UNCHANGED vars

Next ==
    \/ \E S \in SUBSET Session : A4(S)
    \/ \E S \in SUBSET Session : A5(S)
    \/ \E S \in SUBSET Session : A7(S)
    \/ \E S \in SUBSET Session : A1(S)
    \/ \E S \in SUBSET Session : A2(S)
    \/ \E S \in SUBSET Session : A6(S)
    \/ \E S \in SUBSET Session : A3(S)
    \/ A8

O4 == \A s \in Session : WF_vars(A7({s}))

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ O4

O8 ==
    \A s \in Session :
        []((V1[s] = O12) => (V1'[s] = O12))

O7 ==
    \A s \in Session :
        (V1[s] = O14) ~>
            (V1[s] = O13 \/ V1[s] = O10 \/ V1[s] = O11)

=============================================================================
