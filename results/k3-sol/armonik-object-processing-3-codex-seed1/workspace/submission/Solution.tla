------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

VARIABLES V2, V3, V1

vars == <<V2, V3, V1>>

(* Lifecycle values. *)
O8  == "aborted"
O9  == "completed"
O11 == "purged"
O12 == "registered"
O13 == "unknown"
O10 == {O13, O12, O9, O8, O11}

(* A valid operation argument is a nonempty set of objects. *)
O7 == (SUBSET Object) \ {{}}

(* Sets that the lifecycle map derives. *)
O24 == {o \in Object : V2[o] = O13}
O21 == {o \in Object : V2[o] = O12}
O2  == {o \in Object : V2[o] = O9}
O1  == {o \in Object : V2[o] = O8}
O19 == {o \in Object : V2[o] = O11}

OP3Assumptions == IsDenumerableSet(Object)

ASSUME OP3Assumptions

O23 ==
    /\ V2 \in [Object -> O10]
    /\ V3 \subseteq Object
    /\ V1 \subseteq Object

Init ==
    /\ V2 = [o \in Object |-> O13]
    /\ V3 = {}
    /\ V1 = {}

A5(O) ==
    /\ O \in O7
    /\ O \subseteq O24
    /\ V2' = [o \in Object |-> IF o \in O THEN O12 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

A6(O) ==
    /\ O \in O7
    /\ O \subseteq (O21 \union O2 \union O1) \ V1
    /\ V3' = V3 \union O
    /\ UNCHANGED <<V2, V1>>

A8(O) ==
    /\ O \in O7
    /\ O \subseteq V3 \ V1
    /\ V3' = V3 \ O
    /\ UNCHANGED <<V2, V1>>

A2(O) ==
    /\ O \in O7
    /\ O \subseteq O21 \ V1
    /\ V2' = [o \in Object |-> IF o \in O THEN O9 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

A1(O) ==
    /\ O \in O7
    /\ O \subseteq O21 \ V1
    /\ V2' = [o \in Object |-> IF o \in O THEN O8 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

A4(O) ==
    /\ O \in O7
    /\ O \subseteq O2
    /\ V2' = [o \in Object |-> IF o \in O THEN O11 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

A3(O) ==
    /\ O \in O7
    /\ O \subseteq O21 \union O1 \union O19
    /\ O \cap O21 \cap V3 = {}
    /\ V1' = V1 \union O
    /\ UNCHANGED <<V2, V3>>

A7 ==
    /\ V3 \subseteq O2 \union O1 \union O19
    /\ UNCHANGED vars

Next ==
    \/ \E O \in O7 : A5(O)
    \/ \E O \in O7 : A6(O)
    \/ \E O \in O7 : A8(O)
    \/ \E O \in O7 : A2(O)
    \/ \E O \in O7 : A1(O)
    \/ \E O \in O7 : A4(O)
    \/ \E O \in O7 : A3(O)
    \/ A7

(* These named actions apply progress only while one object is a target. *)
O14(o) == (o \in V3) /\ A1({o})

O15(o) == (o \in V3) /\ A2({o})

O16(o) ==
    /\ WF_vars(O14(o))
    /\ WF_vars(O15(o))

O6 == \A o \in Object : O16(o)

Spec == Init /\ [][Next]_vars /\ O6

(* Safety and permanence properties. *)
O5 == V1 \cap O24 = {}

O22 == V1 \cap V3 \cap O21 = {}

O3 ==
    /\ V1 \subseteq O21 \union O1 \union O19
    /\ V1 \cap O2 = {}

O17 ==
    \A o \in Object : [](o \in V1 => [](o \in V1))

O18 ==
    \A o \in Object : [](o \in O19 => [](o \in O19))

O4 ==
    \A o \in Object :
        /\ \A state \in O10 :
               []((o \in V1 /\ V2[o] = state) => [](V2[o] = state))
        /\ []((o \in V1 /\ o \in V3) => [](o \in V3))
        /\ []((o \in V1 /\ o \notin V3) => [](o \notin V3))

(* The level-2 view maps a purged object to a completed object. *)
O25 ==
    [o \in Object |-> IF V2[o] = O11 THEN O9 ELSE V2[o]]

L2Vars == <<O25, V3>>

L2Init ==
    /\ O25 = [o \in Object |-> O13]
    /\ V3 = {}

L2A5(O) ==
    /\ O \in O7
    /\ O \subseteq {o \in Object : O25[o] = O13}
    /\ O25' = [o \in Object |-> IF o \in O THEN O12 ELSE O25[o]]
    /\ UNCHANGED V3

L2A6(O) ==
    LET Eligible == {o \in Object : O25[o] \in {O12, O9, O8}}
    IN  /\ O \in O7
        /\ O \subseteq Eligible
        /\ V3' = V3 \union O
        /\ UNCHANGED O25

L2A8(O) ==
    /\ O \in O7
    /\ O \subseteq V3
    /\ V3' = V3 \ O
    /\ UNCHANGED O25

L2A2(O) ==
    /\ O \in O7
    /\ O \subseteq {o \in Object : O25[o] = O12}
    /\ O25' = [o \in Object |-> IF o \in O THEN O9 ELSE O25[o]]
    /\ UNCHANGED V3

L2A1(O) ==
    /\ O \in O7
    /\ O \subseteq {o \in Object : O25[o] = O12}
    /\ O25' = [o \in Object |-> IF o \in O THEN O8 ELSE O25[o]]
    /\ UNCHANGED V3

L2A7 ==
    LET Terminal == {o \in Object : O25[o] \in {O9, O8}}
    IN  /\ V3 \subseteq Terminal
        /\ UNCHANGED L2Vars

L2Next ==
    \/ \E O \in O7 : L2A5(O)
    \/ \E O \in O7 : L2A6(O)
    \/ \E O \in O7 : L2A8(O)
    \/ \E O \in O7 : L2A2(O)
    \/ \E O \in O7 : L2A1(O)
    \/ L2A7

L2Pending(o) == o \in V3 /\ O25[o] = O12

(* This formula is equivalent to both weak-fair singleton outcomes in level 2. *)
L2Fairness ==
    \A o \in Object : L2Pending(o) ~> ~L2Pending(o)

O20 == L2Init /\ [][L2Next]_L2Vars /\ L2Fairness

=============================================================================
