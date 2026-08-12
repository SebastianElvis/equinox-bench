----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANT Object

VARIABLES V1, V2

vars == <<V1, V2>>

IsDenumerableSet(S) ==
    \E f \in [S -> Nat] :
        \A x, y \in S : (f[x] = f[y]) => (x = y)

OP2Assumptions == IsDenumerableSet(Object)

ASSUME OP2Assumptions

O4 == INSTANCE Level1

O10 == O4!Unknown
O9 == O4!Registered
O7 == O4!Finalized
O6 == "completed"
O5 == "aborted"

O8 == {O10, O9, O6, O5}

O19 == {o \in Object : V1[o] = O10}
O17 == {o \in Object : V1[o] = O9}
O2 == {o \in Object : V1[o] = O6}
O1 == {o \in Object : V1[o] = O5}

O11 == {O6, O5}
O12 == O2 \cup O1
O13 == V2 \subseteq O12

O18 ==
    /\ V1 \in [Object -> O8]
    /\ V2 \subseteq Object

Init ==
    /\ V1 = [o \in Object |-> O10]
    /\ V2 = {}

A3(O) ==
    /\ O # {}
    /\ O \subseteq O19
    /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
    /\ UNCHANGED V2

A4(O) ==
    /\ O # {}
    /\ O \subseteq (O17 \cup O2 \cup O1)
    /\ V2' = V2 \cup O
    /\ UNCHANGED V1

A6(O) ==
    /\ O # {}
    /\ O \subseteq V2
    /\ V2' = V2 \ O
    /\ UNCHANGED V1

A2(O) ==
    /\ O # {}
    /\ O \subseteq O17
    /\ V1' = [o \in Object |-> IF o \in O THEN O6 ELSE V1[o]]
    /\ UNCHANGED V2

A1(O) ==
    /\ O # {}
    /\ O \subseteq O17
    /\ V1' = [o \in Object |-> IF o \in O THEN O5 ELSE V1[o]]
    /\ UNCHANGED V2

A5 ==
    /\ O13
    /\ UNCHANGED vars

Next ==
    \/ (\E O \in SUBSET Object :
          A3(O) \/ A4(O) \/ A6(O) \/ A2(O) \/ A1(O))
    \/ A5

O3 ==
    \A o \in Object :
        /\ WF_vars(A2({o}) /\ o \in V2)
        /\ WF_vars(A1({o}) /\ o \in V2)

Spec == Init /\ [][Next]_vars /\ O3

O14 ==
    /\ \A o \in Object :
          [](V1[o] = O6 => [](V1[o] = O6))
    /\ \A o \in Object :
          [](V1[o] = O5 => [](V1[o] = O5))

O20 ==
    [o \in Object |->
        IF V1[o] \in O11 THEN O7 ELSE V1[o]]

O15 == INSTANCE Level1 WITH V1 <- O20

O16 == O15!Spec

=============================================================================
