---------------- MODULE Solution ----------------
EXTENDS FiniteSets

\* This module models the lifecycle of each object.

CONSTANTS Object, IsDenumerableSet(_)

OP3Assumptions == IsDenumerableSet(Object)

ASSUME OP3Assumptions

\* Lifecycle values.
O13 == "unknown"
O12 == "registered"
O9  == "completed"
O8  == "aborted"
O11 == "purged"

\* O10 is the complete lifecycle value set.
O10 == {O13, O12, O9, O8, O11}

VARIABLES V2, V3, V1

vars == <<V2, V3, V1>>

\* Object sets selected by lifecycle value.
O24 == {o \in Object : V2[o] = O13}
O21 == {o \in Object : V2[o] = O12}
O2  == {o \in Object : V2[o] = O9}
O1  == {o \in Object : V2[o] = O8}
O19 == {o \in Object : V2[o] = O11}

\* These sets state the guards that the actions use.
O7  == Object \ V1
O14 == O21 \cup O2 \cup O1
O15 == O2 \cup O1 \cup O19
O16 == O21 \cup O1 \cup O19

O23 ==
    /\ V2 \in [Object -> O10]
    /\ V3 \subseteq Object
    /\ V1 \subseteq Object

Init ==
    /\ V2 = [o \in Object |-> O13]
    /\ V3 = {}
    /\ V1 = {}

\* Register unknown objects.
A5(O) ==
    /\ O # {}
    /\ O \subseteq O24
    /\ V2' = [o \in Object |-> IF o \in O THEN O12 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

\* Add eligible objects to the target set.
A6(O) ==
    /\ O # {}
    /\ O \subseteq (O14 \cap O7)
    /\ UNCHANGED <<V2, V1>>
    /\ V3' = V3 \cup O

\* Remove nondeleted target objects.
A8(O) ==
    /\ O # {}
    /\ O \subseteq (V3 \cap O7)
    /\ UNCHANGED <<V2, V1>>
    /\ V3' = V3 \ O

\* Complete nondeleted registered objects.
A2(O) ==
    /\ O # {}
    /\ O \subseteq (O21 \cap O7)
    /\ V2' = [o \in Object |-> IF o \in O THEN O9 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

\* Abort nondeleted registered objects.
A1(O) ==
    /\ O # {}
    /\ O \subseteq (O21 \cap O7)
    /\ V2' = [o \in Object |-> IF o \in O THEN O8 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

\* Purge completed data and keep the object metadata.
A4(O) ==
    /\ O # {}
    /\ O \subseteq O2
    /\ V2' = [o \in Object |-> IF o \in O THEN O11 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

\* Delete permitted metadata.  A target registered object is protected.
A3(O) ==
    /\ O # {}
    /\ O \subseteq O16
    /\ O \cap O21 \cap V3 = {}
    /\ UNCHANGED <<V2, V3>>
    /\ V1' = V1 \cup O

\* The scheduler can finish when each target has a terminal outcome.
A7 ==
    /\ V3 \subseteq O15
    /\ UNCHANGED vars

Next ==
    \/ \E O \in SUBSET Object : A5(O)
    \/ \E O \in SUBSET Object : A6(O)
    \/ \E O \in SUBSET Object : A8(O)
    \/ \E O \in SUBSET Object : A2(O)
    \/ \E O \in SUBSET Object : A1(O)
    \/ \E O \in SUBSET Object : A4(O)
    \/ \E O \in SUBSET Object : A3(O)
    \/ A7

\* A targeted object does not wait forever for either terminal outcome.
O6 ==
    \A o \in Object :
        /\ WF_vars((o \in V3) /\ A2({o}))
        /\ WF_vars((o \in V3) /\ A1({o}))

Spec == Init /\ [][Next]_vars /\ O6

\* State safety properties.
O5 == \A o \in V1 : V2[o] # O13

O22 == (V1 \cap V3 \cap O21) = {}

O3 ==
    /\ V1 \subseteq O16
    /\ V1 \cap O2 = {}

\* Transition safety properties.
O17 ==
    [](\A o \in Object : V2[o] = O8 => V2'[o] = O8)

O18 ==
    [](\A o \in Object :
        V2[o] \in {O9, O11} => V2'[o] \in {O9, O11})

O4 ==
    [](\A o \in Object :
        o \in V1 =>
            /\ V2'[o] = V2[o]
            /\ ((o \in V3') = (o \in V3)))

\* Project a purge to a level-2 completed state.
O25 == [o \in Object |-> IF V2[o] = O11 THEN O9 ELSE V2[o]]

\* The remaining definitions are the exact level-2 lifecycle over the
\* projected lifecycle map and the target set.  Deleted metadata is hidden.
L2Vars == <<O25, V3>>

L2Unknown == {o \in Object : O25[o] = O13}
L2Registered == {o \in Object : O25[o] = O12}
L2Completed == {o \in Object : O25[o] = O9}
L2Aborted == {o \in Object : O25[o] = O8}

L2Init ==
    /\ O25 = [o \in Object |-> O13]
    /\ V3 = {}

L2A5(O) ==
    /\ O # {}
    /\ O \subseteq L2Unknown
    /\ O25' = [o \in Object |-> IF o \in O THEN O12 ELSE O25[o]]
    /\ UNCHANGED V3

L2A6(O) ==
    /\ O # {}
    /\ O \subseteq (L2Registered \cup L2Completed \cup L2Aborted)
    /\ UNCHANGED O25
    /\ V3' = V3 \cup O

L2A8(O) ==
    /\ O # {}
    /\ O \subseteq V3
    /\ UNCHANGED O25
    /\ V3' = V3 \ O

L2A2(O) ==
    /\ O # {}
    /\ O \subseteq L2Registered
    /\ O25' = [o \in Object |-> IF o \in O THEN O9 ELSE O25[o]]
    /\ UNCHANGED V3

L2A1(O) ==
    /\ O # {}
    /\ O \subseteq L2Registered
    /\ O25' = [o \in Object |-> IF o \in O THEN O8 ELSE O25[o]]
    /\ UNCHANGED V3

L2A7 ==
    /\ V3 \subseteq (L2Completed \cup L2Aborted)
    /\ UNCHANGED L2Vars

L2Next ==
    \/ \E O \in SUBSET Object : L2A5(O)
    \/ \E O \in SUBSET Object : L2A6(O)
    \/ \E O \in SUBSET Object : L2A8(O)
    \/ \E O \in SUBSET Object : L2A2(O)
    \/ \E O \in SUBSET Object : L2A1(O)
    \/ L2A7

L2Fairness ==
    \A o \in Object :
        /\ WF_L2Vars((o \in V3) /\ L2A2({o}))
        /\ WF_L2Vars((o \in V3) /\ L2A1({o}))

L2Spec == L2Init /\ [][L2Next]_L2Vars /\ L2Fairness

O20 == L2Spec

=============================================================================
