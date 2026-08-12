------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANT Object

VARIABLES V2, V3, V1

vars == <<V2, V3, V1>>

O8  == "aborted"
O9  == "completed"
O11 == "purged"
O12 == "registered"
O13 == "unknown"

O10 == {O13, O12, O9, O8, O11}

IsDenumerableSet(S) ==
    \E f \in [S -> Nat] :
        \A x \in S : \A y \in S : (f[x] = f[y]) => (x = y)

OP3Assumptions == IsDenumerableSet(Object)

ASSUME OP3Assumptions

O24 == {x \in Object : V2[x] = O13}
O21 == {x \in Object : V2[x] = O12}
O2  == {x \in Object : V2[x] = O9}
O1  == {x \in Object : V2[x] = O8}
O19 == {x \in Object : V2[x] = O11}

O23 ==
    /\ V2 \in [Object -> O10]
    /\ V3 \subseteq Object
    /\ V1 \subseteq Object

Init ==
    /\ V2 = [x \in Object |-> O13]
    /\ V3 = {}
    /\ V1 = {}

A5(O) ==
    /\ O \in (SUBSET O24 \ {{}})
    /\ V2' = [x \in Object |-> IF x \in O THEN O12 ELSE V2[x]]
    /\ UNCHANGED <<V3, V1>>

A6(O) ==
    /\ O \in (SUBSET ((O21 \cup O2 \cup O1) \ V1) \ {{}})
    /\ V3' = V3 \cup O
    /\ UNCHANGED <<V2, V1>>

A8(O) ==
    /\ O \in (SUBSET (V3 \ V1) \ {{}})
    /\ V3' = V3 \ O
    /\ UNCHANGED <<V2, V1>>

A2(O) ==
    /\ O \in (SUBSET (O21 \ V1) \ {{}})
    /\ V2' = [x \in Object |-> IF x \in O THEN O9 ELSE V2[x]]
    /\ UNCHANGED <<V3, V1>>

A1(O) ==
    /\ O \in (SUBSET (O21 \ V1) \ {{}})
    /\ V2' = [x \in Object |-> IF x \in O THEN O8 ELSE V2[x]]
    /\ UNCHANGED <<V3, V1>>

A4(O) ==
    /\ O \in (SUBSET O2 \ {{}})
    /\ V2' = [x \in Object |-> IF x \in O THEN O11 ELSE V2[x]]
    /\ UNCHANGED <<V3, V1>>

A3(O) ==
    /\ O \in (SUBSET (O21 \cup O1 \cup O19) \ {{}})
    /\ O \cap O21 \cap V3 = {}
    /\ V1' = V1 \cup O
    /\ UNCHANGED <<V2, V3>>

A7 ==
    /\ V3 \subseteq (O2 \cup O1 \cup O19)
    /\ UNCHANGED vars

Next ==
    \/ A7
    \/ \E O \in (SUBSET Object \ {{}}) :
          \/ A5(O)
          \/ A6(O)
          \/ A8(O)
          \/ A2(O)
          \/ A1(O)
          \/ A4(O)
          \/ A3(O)

O6 ==
    \A x \in Object :
        /\ WF_vars(A2({x}) /\ x \in V3)
        /\ WF_vars(A1({x}) /\ x \in V3)

Spec == Init /\ [][Next]_vars /\ O6

O5 == V1 \cap O24 = {}

O22 == V1 \cap V3 \cap O21 = {}

O3 == V1 \subseteq (O21 \cup O1 \cup O19)

O17 == [][O2 \subseteq (O2' \cup O19')]_vars

O18 == [][O1 \subseteq O1']_vars

O4 ==
    [][\A x \in V1 :
           /\ V2'[x] = V2[x]
           /\ (x \in V3') = (x \in V3)]_vars

O25 ==
    [x \in Object |-> IF V2[x] = O11 THEN O9 ELSE V2[x]]

LOCAL L2 == INSTANCE Level2
    WITH Object <- Object,
         V2 <- O25,
         V3 <- V3,
         O8 <- O8,
         O9 <- O9,
         O12 <- O12,
         O13 <- O13

O20 == L2!Spec

O7  == O23 /\ O5 /\ O22 /\ O3
O14 == O5 /\ O22 /\ O3
O15 == O17 /\ O18 /\ O4
O16 == []O7 /\ O15 /\ O20

=============================================================================
