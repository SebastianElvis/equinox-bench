------------------------------ MODULE Solution ------------------------------
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

VARIABLES V1, V2

vars == <<V1, V2>>

OP1Assumptions == IsDenumerableSet(Object)

ASSUME OP1Assumptions

O12 == "unknown"
O11 == "registered"
O9 == "finalized"

O1 == {O12, O11, O9}

O21 == {o \in Object : V1[o] = O12}
O18 == {o \in Object : V1[o] = O11}
O6 == {o \in Object : V1[o] = O9}

O2 == O18 \cup O6
O7 == V1 \in [Object -> O1]
O8 == V2 \subseteq Object
O10 == V2 \cap O21 = {}
O13 == V2 \subseteq O2
O14 == \A o \in Object : V1[o] = O9 => V1'[o] = O9
O15 == \A o \in Object : o \in V2 => V1[o] # O12
O17 == \A o \in Object : WF_vars(A1({o}) /\ o \in V2)

O20 == /\ O7
       /\ O8

Init == /\ V1 = [o \in Object |-> O12]
        /\ V2 = {}

A2(O) == /\ O # {}
         /\ O \subseteq O21
         /\ V1' = [o \in Object |-> IF o \in O THEN O11 ELSE V1[o]]
         /\ UNCHANGED V2

A3(O) == /\ O # {}
         /\ O \subseteq O2
         /\ V2' = V2 \cup O
         /\ UNCHANGED V1

A5(O) == /\ O # {}
         /\ O \subseteq V2
         /\ V2' = V2 \ O
         /\ UNCHANGED V1

A1(O) == /\ O # {}
         /\ O \subseteq O18
         /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
         /\ UNCHANGED V2

A4 == /\ V2 \subseteq O6
      /\ UNCHANGED vars

Next == \/ (\E O \in SUBSET Object : A2(O))
        \/ (\E O \in SUBSET Object : A3(O))
        \/ (\E O \in SUBSET Object : A5(O))
        \/ (\E O \in SUBSET Object : A1(O))
        \/ A4

O5 == \A o \in Object : WF_vars(A1({o}) /\ o \in V2)

Spec == Init /\ [][Next]_vars /\ O5

O19 == O10

O16 == []O14

O3 == \A o \in Object :
        (<>[](o \in V2)) => <>(V1[o] = O9)

O4 == \A o \in Object :
        (o \in V2) ~> (V1[o] = O9 \/ o \notin V2)

=============================================================================
