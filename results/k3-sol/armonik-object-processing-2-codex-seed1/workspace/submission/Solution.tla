---------------------------- MODULE Solution ----------------------------
EXTENDS Naturals, FiniteSets

CONSTANT Object

VARIABLES V1, V2

vars == <<V1, V2>>

O10 == "O10"
O9  == "O9"
O6  == "O6"
O5  == "O5"

O4 == {O10, O9, O6, O5}
O7 == {O6, O5}

O19 == {o \in Object : V1[o] = O10}
O17 == {o \in Object : V1[o] = O9}
O2  == {o \in Object : V1[o] = O6}
O1  == {o \in Object : V1[o] = O5}
O8  == O17 \cup O2 \cup O1

IsDenumerableSet(S) ==
    \E f \in [Nat -> S] : \A x \in S : \E n \in Nat : f[n] = x

OP2Assumptions == IsDenumerableSet(Object)

ASSUME OP2Assumptions

O18 ==
    /\ V1 \in [Object -> O4]
    /\ V2 \subseteq Object

Init ==
    /\ V1 = [o \in Object |-> O10]
    /\ V2 = {}

A3(O) ==
    /\ O \subseteq O19
    /\ O # {}
    /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
    /\ UNCHANGED V2

A4(O) ==
    /\ O \subseteq O8
    /\ O # {}
    /\ V2' = V2 \cup O
    /\ UNCHANGED V1

A6(O) ==
    /\ O \subseteq V2
    /\ O # {}
    /\ V2' = V2 \ O
    /\ UNCHANGED V1

A2(O) ==
    /\ O \subseteq O17
    /\ O # {}
    /\ V1' = [o \in Object |-> IF o \in O THEN O6 ELSE V1[o]]
    /\ UNCHANGED V2

A1(O) ==
    /\ O \subseteq O17
    /\ O # {}
    /\ V1' = [o \in Object |-> IF o \in O THEN O5 ELSE V1[o]]
    /\ UNCHANGED V2

A5 ==
    /\ V2 \subseteq O2 \cup O1
    /\ UNCHANGED vars

Next ==
    \/ \E O \in SUBSET Object : A3(O)
    \/ \E O \in SUBSET Object : A4(O)
    \/ \E O \in SUBSET Object : A6(O)
    \/ \E O \in SUBSET Object : A2(O)
    \/ \E O \in SUBSET Object : A1(O)
    \/ A5

O3 ==
    \A o \in Object :
        /\ WF_vars(A2({o}) /\ o \in V2)
        /\ WF_vars(A1({o}) /\ o \in V2)

Spec == Init /\ [][Next]_vars /\ O3

O11 == [][O2 \subseteq O2']_vars
O12 == [][O1 \subseteq O1']_vars
O14 == O11 /\ O12

O13 ==
    [o \in Object |-> IF V1[o] \in O7 THEN O6 ELSE V1[o]]

O15 == <<O13, V2>>

O20 == INSTANCE Level1
           WITH Object <- Object,
                V1 <- O13,
                V2 <- V2

O16 == O20!Spec

=============================================================================
