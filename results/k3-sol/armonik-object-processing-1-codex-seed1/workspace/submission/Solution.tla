----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANT Object

IsDenumerableSet(S) ==
    \/ S = {}
    \/ \E f \in [S -> Nat] :
          \A x, y \in S : f[x] = f[y] => x = y

OP1Assumptions == IsDenumerableSet(Object)

ASSUME OP1Assumptions

O12 == "unknown"
O11 == "registered"
O9  == "finalized"

O7 == {O12, O11, O9}

VARIABLES V1, V2

vars == <<V1, V2>>

O21 == {o \in Object : V1[o] = O12}
O18 == {o \in Object : V1[o] = O11}
O6  == {o \in Object : V1[o] = O9}

O14 == V1 \in [Object -> O7]
O15 == V2 \subseteq Object
O20 == O14 /\ O15

O10 == O21 \cup O18 \cup O6 = Object
O13 == /\ O21 \cap O18 = {}
       /\ O21 \cap O6 = {}
       /\ O18 \cap O6 = {}
O17 == V2 \cap O21 = {}
O8  == V2 \subseteq O18 \cup O6
O1  == O10 /\ O13
O2  == O17 /\ O8

Init ==
    /\ V1 = [o \in Object |-> O12]
    /\ V2 = {}

A2(O) ==
    /\ O # {}
    /\ O \subseteq O21
    /\ V1' = [o \in Object |-> IF o \in O THEN O11 ELSE V1[o]]
    /\ UNCHANGED V2

A3(O) ==
    /\ O # {}
    /\ O \subseteq O18 \cup O6
    /\ V2' = V2 \cup O
    /\ UNCHANGED V1

A5(O) ==
    /\ O # {}
    /\ O \subseteq V2
    /\ V2' = V2 \ O
    /\ UNCHANGED V1

A1(O) ==
    /\ O # {}
    /\ O \subseteq O18
    /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
    /\ UNCHANGED V2

A4 ==
    /\ V2 \subseteq O6
    /\ UNCHANGED vars

Next ==
    \/ \E O \in (SUBSET Object) \ {{}} :
          A2(O) \/ A3(O) \/ A5(O) \/ A1(O)
    \/ A4

O5 == \A o \in Object : WF_vars(A1({o}) /\ o \in V2)

Spec == Init /\ [][Next]_vars /\ O5

O19 == V2 \cap O21 = {}

O16 == [](
    \A o \in Object : V1[o] = O9 => [](V1[o] = O9)
)

O3 == \A o \in Object :
    (<>[](o \in V2)) => <>(V1[o] = O9)

O4 == \A o \in Object :
    (o \in V2) ~> (V1[o] = O9 \/ o \notin V2)

=============================================================================
