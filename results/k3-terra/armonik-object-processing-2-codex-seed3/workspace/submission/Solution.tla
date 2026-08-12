---------------- MODULE Solution ----------------
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet
VARIABLES V1, V2

vars == <<V1, V2>>

O5 == "aborted"
O6 == "completed"
O9 == "registered"
O10 == "unknown"

O4 == "finalized"
O7 == {O10, O9, O6, O5}

OP2Assumptions == IsDenumerableSet(Object)
ASSUME OP2Assumptions

O19 == {o \in Object : V1[o] = O10}
O17 == {o \in Object : V1[o] = O9}
O2 == {o \in Object : V1[o] = O6}
O1 == {o \in Object : V1[o] = O5}

O18 ==
    /\ V1 \in [Object -> O7]
    /\ V2 \subseteq Object

Init ==
    /\ V1 = [o \in Object |-> O10]
    /\ V2 = {}

A3(O) ==
    /\ O \subseteq Object
    /\ O # {}
    /\ O \subseteq O19
    /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
    /\ UNCHANGED V2

A4(O) ==
    /\ O \subseteq Object
    /\ O # {}
    /\ O \subseteq (O17 \cup O2 \cup O1) \ V2
    /\ UNCHANGED V1
    /\ V2' = V2 \cup O

A6(O) ==
    /\ O \subseteq Object
    /\ O # {}
    /\ O \subseteq V2
    /\ UNCHANGED V1
    /\ V2' = V2 \ O

A2(O) ==
    /\ O \subseteq Object
    /\ O # {}
    /\ O \subseteq O17 \cap V2
    /\ V1' = [o \in Object |-> IF o \in O THEN O6 ELSE V1[o]]
    /\ UNCHANGED V2

A1(O) ==
    /\ O \subseteq Object
    /\ O # {}
    /\ O \subseteq O17 \cap V2
    /\ V1' = [o \in Object |-> IF o \in O THEN O5 ELSE V1[o]]
    /\ UNCHANGED V2

A5 ==
    /\ V2 \subseteq (O2 \cup O1)
    /\ UNCHANGED vars

Next ==
    \/ \E O \in SUBSET Object :
        \/ A3(O)
        \/ A4(O)
        \/ A6(O)
        \/ A2(O)
        \/ A1(O)
    \/ A5

O3 ==
    \A o \in Object :
        /\ WF_vars(A2({o}))
        /\ WF_vars(A1({o}))

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ O3

O14 ==
    [] (\A o \in Object :
        /\ (V1[o] = O6) => (V1'[o] = O6)
        /\ (V1[o] = O5) => (V1'[o] = O5))

O20 == [o \in Object |->
    IF V1[o] \in {O6, O5} THEN O4 ELSE V1[o]]

O8 == {o \in Object : O20[o] = O10}
O11 == {o \in Object : O20[o] = O9}
O12 == {o \in Object : O20[o] = O4}
O13 == V2 \subseteq O12

O15 == INSTANCE Level1
    WITH Object <- Object,
         V1 <- O20,
         V2 <- V2

O16 == O15!Spec

=================================================
