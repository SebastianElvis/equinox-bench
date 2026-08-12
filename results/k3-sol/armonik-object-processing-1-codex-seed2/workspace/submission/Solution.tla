------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANT Object

VARIABLES V1, V2

vars == <<V1, V2>>

(* This definition accepts each set that has a bijection with Nat. *)
IsDenumerableSet(S) ==
    \E f \in [Nat -> S] :
        /\ \A m, n \in Nat : f[m] = f[n] => m = n
        /\ \A x \in S : \E n \in Nat : f[n] = x

OP1Assumptions == IsDenumerableSet(Object)

ASSUME OP1Assumptions

O12 == "unknown"
O11 == "registered"
O9  == "finalized"

O10 == {O12, O11, O9}

O21 == {o \in Object : V1[o] = O12}
O18 == {o \in Object : V1[o] = O11}
O6  == {o \in Object : V1[o] = O9}

(* These operators expose useful views of the lifecycle state. *)
O1  == DOMAIN V1
O2  == (SUBSET Object) \ {{}}
O7  == V2 \subseteq O6
O8  == O18 \cup O6
O13 == V2 \cap O18
O14 == V2 \cap O6
O15 == O21 \cup O18 \cup O6
O17 == V2 \subseteq (O18 \cup O6)

O20 ==
    /\ V1 \in [Object -> O10]
    /\ V2 \in SUBSET Object

Init ==
    /\ V1 = [o \in Object |-> O12]
    /\ V2 = {}

A2(O) ==
    /\ O \in (SUBSET O21) \ {{}}
    /\ V1' = [o \in Object |-> IF o \in O THEN O11 ELSE V1[o]]
    /\ UNCHANGED V2

A3(O) ==
    /\ O \in (SUBSET (O18 \cup O6)) \ {{}}
    /\ V2' = V2 \cup O
    /\ UNCHANGED V1

A5(O) ==
    /\ O \in (SUBSET V2) \ {{}}
    /\ V2' = V2 \ O
    /\ UNCHANGED V1

A1(O) ==
    /\ O \in (SUBSET O18) \ {{}}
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

O5 ==
    \A o \in Object : WF_vars((o \in V2) /\ A1({o}))

Spec == Init /\ [][Next]_vars /\ O5

O19 == O21 \cap V2 = {}

O16 ==
    \A o \in Object : [](o \in O6 => [](o \in O6))

O3 ==
    \A o \in Object : (<>[](o \in V2)) => <>(o \in O6)

O4 ==
    \A o \in Object : (o \in V2) ~> ((o \in O6) \/ (o \notin V2))

=============================================================================
