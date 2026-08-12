------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANT Object

VARIABLES V1, V2

vars == <<V1, V2>>

O12 == "unknown"
O11 == "registered"
O9  == "finalized"

O10 == {O12, O11, O9}

IsDenumerableSet(S) ==
    \/ S = {}
    \/ \E f \in [Nat -> S] :
          \A x \in S : \E n \in Nat : f[n] = x

OP1Assumptions == IsDenumerableSet(Object)

ASSUME OP1Assumptions

O21 == {o \in Object : V1[o] = O12}
O18 == {o \in Object : V1[o] = O11}
O6  == {o \in Object : V1[o] = O9}

O20 ==
    /\ V1 \in [Object -> O10]
    /\ V2 \subseteq Object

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
    /\ O \subseteq (O18 \cup O6)
    /\ V2' = V2 \cup O
    /\ UNCHANGED V1

A5(O) ==
    /\ O # {}
    /\ O \subseteq V2
    /\ V2' = V2 \ O
    /\ UNCHANGED V1

A1(O) ==
    /\ O # {}
    /\ O \subseteq (O18 \cap V2)
    /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
    /\ UNCHANGED V2

A4 ==
    /\ V2 \subseteq O6
    /\ UNCHANGED vars

Next ==
    \/ \E O \in SUBSET Object : A2(O)
    \/ \E O \in SUBSET Object : A3(O)
    \/ \E O \in SUBSET Object : A5(O)
    \/ \E O \in SUBSET Object : A1(O)
    \/ A4

O5 == \A o \in Object : WF_vars(A1({o}))

Spec == Init /\ [][Next]_vars /\ O5

O19 == O21 \cap V2 = {}

O16 == \A o \in Object : [](V1[o] = O9 => [](V1[o] = O9))

O3 ==
    \A o \in Object :
        (<>[](o \in V2)) => <>(V1[o] = O9)

O4 ==
    \A o \in Object :
        (o \in V2) ~> (V1[o] = O9 \/ o \notin V2)

\* These aliases keep all public operator names available.
O1  == O3
O2  == O4
O7  == O20
O8  == O10
O13 == O19
O14 == O16
O15 == O5
O17 == O21 \cup O18 \cup O6

=============================================================================
