---------------- MODULE Solution ----------------
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

VARIABLES V2, V3, V1

vars == <<V2, V3, V1>>

OP3Assumptions == IsDenumerableSet(Object)

ASSUME OP3Assumptions

O13 == "unknown"
O12 == "registered"
O9 == "completed"
O8 == "aborted"
O11 == "purged"

O24 == {o \in Object : V2[o] = O13}
O21 == {o \in Object : V2[o] = O12}
O2 == {o \in Object : V2[o] = O9}
O1 == {o \in Object : V2[o] = O8}
O19 == {o \in Object : V2[o] = O11}

O23 ==
    /\ V2 \in [Object -> {O13, O12, O9, O8, O11}]
    /\ V3 \subseteq Object
    /\ V1 \subseteq Object

Init ==
    /\ V2 = [o \in Object |-> O13]
    /\ V3 = {}
    /\ V1 = {}

A5(O) ==
    /\ O # {}
    /\ O \subseteq O24
    /\ V2' = [o \in Object |-> IF o \in O THEN O12 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

A6(O) ==
    /\ O # {}
    /\ O \subseteq ((O21 \cup O2 \cup O1) \ V1)
    /\ V3' = V3 \cup O
    /\ UNCHANGED <<V2, V1>>

A8(O) ==
    /\ O # {}
    /\ O \subseteq (V3 \ V1)
    /\ V3' = V3 \ O
    /\ UNCHANGED <<V2, V1>>

A2(O) ==
    /\ O # {}
    /\ O \subseteq (O21 \ V1)
    /\ V2' = [o \in Object |-> IF o \in O THEN O9 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

A1(O) ==
    /\ O # {}
    /\ O \subseteq (O21 \ V1)
    /\ V2' = [o \in Object |-> IF o \in O THEN O8 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

A4(O) ==
    /\ O # {}
    /\ O \subseteq O2
    /\ V2' = [o \in Object |-> IF o \in O THEN O11 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

A3(O) ==
    /\ O # {}
    /\ O \subseteq (O21 \cup O1 \cup O19)
    /\ O \cap O21 \cap V3 = {}
    /\ V1' = V1 \cup O
    /\ UNCHANGED <<V2, V3>>

A7 ==
    /\ \A o \in V3 : V2[o] \in {O9, O8, O11}
    /\ UNCHANGED vars

A2ForTarget(O) == /\ O \subseteq V3
                  /\ A2(O)

A1ForTarget(O) == /\ O \subseteq V3
                  /\ A1(O)

Next ==
    \/ \E O \in SUBSET Object :
        \/ A5(O)
        \/ A6(O)
        \/ A8(O)
        \/ A2(O)
        \/ A1(O)
        \/ A2ForTarget(O)
        \/ A1ForTarget(O)
        \/ A4(O)
        \/ A3(O)
    \/ A7

O6 ==
    \A o \in Object :
        /\ WF_vars(A2ForTarget({o}))
        /\ WF_vars(A1ForTarget({o}))

Spec == Init /\ [][Next]_vars /\ O6

O5 == V1 \cap O24 = {}

O22 == V1 \cap V3 \cap O21 = {}

O3 == V1 \subseteq (O21 \cup O1 \cup O19)

O17Step == \A o \in Object : V2[o] = O8 => V2'[o] = O8

O17 == [] [O17Step]_vars

O18Step == \A o \in Object : V2[o] = O11 => V2'[o] = O11

O18 == [] [O18Step]_vars

O4Step ==
    \A o \in Object :
        o \in V1 =>
            /\ V2'[o] = V2[o]
            /\ (o \in V3) = (o \in V3')

O4 == [] [O4Step]_vars

Project(F) ==
    [o \in Object |-> IF F[o] = O11 THEN O9 ELSE F[o]]

O25 == Project(V2)

O16 == <<O25, V3>>

O7 ==
    /\ O25 = [o \in Object |-> O13]
    /\ V3 = {}

L2A5(O) ==
    /\ O # {}
    /\ O \subseteq {o \in Object : O25[o] = O13}
    /\ Project(V2') =
        [o \in Object |-> IF o \in O THEN O12 ELSE O25[o]]
    /\ UNCHANGED V3

L2A6(O) ==
    /\ O # {}
    /\ O \subseteq {o \in Object : O25[o] \in {O12, O9, O8}}
    /\ V3' = V3 \cup O
    /\ Project(V2') = O25

L2A8(O) ==
    /\ O # {}
    /\ O \subseteq V3
    /\ V3' = V3 \ O
    /\ Project(V2') = O25

L2A2(O) ==
    /\ O # {}
    /\ O \subseteq {o \in Object : O25[o] = O12}
    /\ Project(V2') =
        [o \in Object |-> IF o \in O THEN O9 ELSE O25[o]]
    /\ UNCHANGED V3

L2A1(O) ==
    /\ O # {}
    /\ O \subseteq {o \in Object : O25[o] = O12}
    /\ Project(V2') =
        [o \in Object |-> IF o \in O THEN O8 ELSE O25[o]]
    /\ UNCHANGED V3

L2A7 ==
    /\ \A o \in V3 : O25[o] \in {O9, O8}
    /\ Project(V2') = O25
    /\ UNCHANGED V3

L2Stutter ==
    /\ Project(V2') = O25
    /\ V3' = V3

L2A2ForTarget(O) == /\ O \subseteq V3
                    /\ L2A2(O)

L2A1ForTarget(O) == /\ O \subseteq V3
                    /\ L2A1(O)

O10 ==
    \/ \E O \in SUBSET Object :
        \/ L2A5(O)
        \/ L2A6(O)
        \/ L2A8(O)
        \/ L2A2(O)
        \/ L2A1(O)
        \/ L2A2ForTarget(O)
        \/ L2A1ForTarget(O)
    \/ L2A7
    \/ L2Stutter

O14 ==
    \A o \in Object :
        /\ WF_vars(L2A2ForTarget({o}))
        /\ WF_vars(L2A1ForTarget({o}))

O15 == O7 /\ [][O10]_vars /\ O14

O20 == O15

=================================================
