---- MODULE Solution ----
\* A faithful candidate whose state labels use their own spelling.
EXTENDS FiniteSets

CONSTANTS Object

VARIABLES V1, V2

vars == <<V1, V2>>

O12 == "unknown"
O11 == "registered"
O9 == "finalized"
O8 == "completed"
O7 == "aborted"
O10 == "purged"

O13 == {O12, O11, O9}
O14 == {O12, O11, O8, O7}
O15 == {O12, O11, O8, O7, O10}

O21 == {o \in Object : V1[o] = O12}
O18 == {o \in Object : V1[o] = O11}
O6 == {o \in Object : V1[o] = O9}
O2 == {o \in Object : V1[o] = O8}
O1 == {o \in Object : V1[o] = O7}
O17 == {o \in Object : V1[o] = O10}

O20 ==
    /\ V1 \in [Object -> O13]
    /\ V2 \in SUBSET Object

Init ==
    /\ V1 = [o \in Object |-> O12]
    /\ V2 = {}

A2(O) ==
    /\ O /= {} /\ O \subseteq O21
    /\ V1' = [o \in Object |-> IF o \in O THEN O11 ELSE V1[o]]
    /\ UNCHANGED V2

A3(O) ==
    /\ O /= {} /\ O \subseteq (O18 \union O6)
    /\ V2' = V2 \union O
    /\ UNCHANGED V1

A5(O) ==
    /\ O /= {} /\ O \subseteq V2
    /\ V2' = V2 \ O
    /\ UNCHANGED V1

A1(O) ==
    /\ O /= {} /\ O \subseteq O18
    /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
    /\ UNCHANGED V2

A4 ==
    /\ V2 \subseteq O6
    /\ UNCHANGED vars

Next ==
    \/ \E O \in SUBSET Object :
        \/ A2(O)
        \/ A3(O)
        \/ A5(O)
        \/ A1(O)
    \/ A4

O5 == \A o \in Object : WF_vars(o \in V2 /\ A1({o}))

Spec == Init /\ [][Next]_vars /\ O5

O19 == V2 \intersect O21 = {}
O16 == \A o \in Object : [](o \in O6 => [](o \in O6))
O3 == \A o \in Object : <>[](o \in V2) => <>(o \in O6)
O4 == \A o \in Object : o \in V2 ~> (o \in O6 \/ ~ o \in V2)
====
