------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANT Session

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

IsDenumerableSet(S) ==
    \/ S = {}
    \/ \E f \in [Nat -> S] :
          \A value \in S : \E n \in Nat : f[n] = value

SP1Assumptions == IsDenumerableSet(Session)

ASSUME SP1Assumptions

O19 == {session \in Session : V1[session] = O16}
O5  == {session \in Session : V1[session] = O13}
O6  == {session \in Session : V1[session] = O14}
O1  == {session \in Session : V1[session] = O10}
O2  == {session \in Session : V1[session] = O11}
O9  == {session \in Session : V1[session] = O15}
O3  == {session \in Session : V1[session] = O12}

O18 == V1 \in [Session -> O17]

Init == V1 = [session \in Session |-> O16]

A4(S) ==
    /\ S # {}
    /\ S \subseteq O19
    /\ V1' = [session \in Session |->
                 IF session \in S THEN O13 ELSE V1[session]]

A5(S) ==
    /\ S # {}
    /\ S \subseteq O5
    /\ V1' = [session \in Session |->
                 IF session \in S THEN O14 ELSE V1[session]]

A7(S) ==
    /\ S # {}
    /\ S \subseteq O6
    /\ V1' = [session \in Session |->
                 IF session \in S THEN O13 ELSE V1[session]]

A1(S) ==
    /\ S # {}
    /\ S \subseteq (O5 \cup O6)
    /\ V1' = [session \in Session |->
                 IF session \in S THEN O10 ELSE V1[session]]

A2(S) ==
    /\ S # {}
    /\ S \subseteq (O5 \cup O6 \cup O1)
    /\ V1' = [session \in Session |->
                 IF session \in S THEN O11 ELSE V1[session]]

A6(S) ==
    /\ S # {}
    /\ S \subseteq O2
    /\ V1' = [session \in Session |->
                 IF session \in S THEN O15 ELSE V1[session]]

A3(S) ==
    /\ S # {}
    /\ S \subseteq O9
    /\ V1' = [session \in Session |->
                 IF session \in S THEN O12 ELSE V1[session]]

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

O4 == \A session \in Session : WF_vars(A7({session}))

Spec == Init /\ [][Next]_vars /\ O4

O8 ==
    \A session \in Session :
      [](V1[session] = O12 => [](V1[session] = O12))

O7 ==
    \A session \in Session :
      (V1[session] = O14) ~>
        (V1[session] \in {O13, O10, O11})

=============================================================================
