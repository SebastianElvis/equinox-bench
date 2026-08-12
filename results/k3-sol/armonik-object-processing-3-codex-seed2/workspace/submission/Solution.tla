------------------------------ MODULE Solution ------------------------------
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

VARIABLES V2, V3, V1

vars == <<V2, V3, V1>>

\* Lifecycle-state values.
O13 == "unknown"
O12 == "registered"
O9  == "completed"
O8  == "aborted"
O11 == "purged"

\* Sets that are derived from the lifecycle map.
O24 == {o \in Object : V2[o] = O13}
O21 == {o \in Object : V2[o] = O12}
O2  == {o \in Object : V2[o] = O9}
O1  == {o \in Object : V2[o] = O8}
O19 == {o \in Object : V2[o] = O11}

OP3Assumptions ==
    IsDenumerableSet(Object)

ASSUME OP3Assumptions

O23 ==
    /\ V2 \in [Object -> {O13, O12, O9, O8, O11}]
    /\ V3 \subseteq Object
    /\ V1 \subseteq Object

Init ==
    /\ V2 = [o \in Object |-> O13]
    /\ V3 = {}
    /\ V1 = {}

\* Register unknown objects.
A5(O) ==
    /\ O \in SUBSET O24
    /\ O # {}
    /\ V2' = [o \in Object |->
                  IF o \in O THEN O12 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

\* Add eligible objects to the target set.
A6(O) ==
    /\ O \in SUBSET ((O21 \cup O2 \cup O1) \ V1)
    /\ O # {}
    /\ V3' = V3 \cup O
    /\ UNCHANGED <<V2, V1>>

\* Remove nondeleted objects from the target set.
A8(O) ==
    /\ O \in SUBSET (V3 \ V1)
    /\ O # {}
    /\ V3' = V3 \ O
    /\ UNCHANGED <<V2, V1>>

\* Complete nondeleted registered objects.
A2(O) ==
    /\ O \in SUBSET (O21 \ V1)
    /\ O # {}
    /\ V2' = [o \in Object |->
                  IF o \in O THEN O9 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

\* Abort nondeleted registered objects.
A1(O) ==
    /\ O \in SUBSET (O21 \ V1)
    /\ O # {}
    /\ V2' = [o \in Object |->
                  IF o \in O THEN O8 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

\* Purge completed data. Metadata stays present.
A4(O) ==
    /\ O \in SUBSET O2
    /\ O # {}
    /\ V2' = [o \in Object |->
                  IF o \in O THEN O11 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

\* Delete metadata. A targeted registered object cannot be deleted.
A3(O) ==
    /\ O \in SUBSET (O21 \cup O1 \cup O19)
    /\ O # {}
    /\ O \cap O21 \cap V3 = {}
    /\ V1' = V1 \cup O
    /\ UNCHANGED <<V2, V3>>

\* This operation observes that all current targets have a terminal outcome.
A7 ==
    /\ V3 \subseteq (O2 \cup O1 \cup O19)
    /\ UNCHANGED vars

Next ==
    \/ A7
    \/ \E O \in SUBSET Object :
          \/ A5(O)
          \/ A6(O)
          \/ A8(O)
          \/ A2(O)
          \/ A1(O)
          \/ A4(O)
          \/ A3(O)

CompleteWhileTargeted(o) ==
    /\ o \in V3
    /\ A2({o})

AbortWhileTargeted(o) ==
    /\ o \in V3
    /\ A1({o})

O6 ==
    \A o \in Object :
        /\ WF_vars(CompleteWhileTargeted(o))
        /\ WF_vars(AbortWhileTargeted(o))

Spec == Init /\ [][Next]_vars /\ O6

\* State safety properties.
O5  == V1 \cap O24 = {}
O22 == V1 \cap V3 \cap O21 = {}
O3  == V1 \subseteq (O21 \cup O1 \cup O19)

\* Terminal outcomes stay terminal.
AbortOutcomeStep ==
    \A o \in Object : V2[o] = O8 => V2'[o] = O8

CompleteOutcomeStep ==
    \A o \in Object :
        V2[o] \in {O9, O11} => V2'[o] \in {O9, O11}

O17 == [][AbortOutcomeStep]_vars
O18 == [][CompleteOutcomeStep]_vars

\* A deleted object keeps its lifecycle state and target membership.
DeletedObjectStep ==
    \A o \in V1 :
        /\ V2'[o] = V2[o]
        /\ (o \in V3' <=> o \in V3)

O4 == [][DeletedObjectStep]_vars

\* Project the level-3 lifecycle map onto the level-2 lifecycle map.
O25 == [o \in Object |-> IF V2[o] = O11 THEN O9 ELSE V2[o]]

\* The remaining observable operators expose the level-2 specification
\* components that the refinement property uses.
O10 == {O13, O12, O9, O8}
O14 == <<O25, V3>>

L2Unknown    == {o \in Object : O25[o] = O13}
L2Registered == {o \in Object : O25[o] = O12}
L2Completed  == {o \in Object : O25[o] = O9}
L2Aborted    == {o \in Object : O25[o] = O8}

O15 ==
    /\ O25 = [o \in Object |-> O13]
    /\ V3 = {}

L2A5(O) ==
    /\ O \in SUBSET L2Unknown
    /\ O # {}
    /\ O25' = [o \in Object |->
                   IF o \in O THEN O12 ELSE O25[o]]
    /\ UNCHANGED V3

L2A6(O) ==
    /\ O \in SUBSET (L2Registered \cup L2Completed \cup L2Aborted)
    /\ O # {}
    /\ V3' = V3 \cup O
    /\ UNCHANGED O25

L2A8(O) ==
    /\ O \in SUBSET V3
    /\ O # {}
    /\ V3' = V3 \ O
    /\ UNCHANGED O25

L2A2(O) ==
    /\ O \in SUBSET L2Registered
    /\ O # {}
    /\ O25' = [o \in Object |->
                   IF o \in O THEN O9 ELSE O25[o]]
    /\ UNCHANGED V3

L2A1(O) ==
    /\ O \in SUBSET L2Registered
    /\ O # {}
    /\ O25' = [o \in Object |->
                   IF o \in O THEN O8 ELSE O25[o]]
    /\ UNCHANGED V3

L2A7 ==
    /\ V3 \subseteq (L2Completed \cup L2Aborted)
    /\ UNCHANGED O14

O16 ==
    \/ L2A7
    \/ \E O \in SUBSET Object :
          \/ L2A5(O)
          \/ L2A6(O)
          \/ L2A8(O)
          \/ L2A2(O)
          \/ L2A1(O)

L2PendingTarget(o) ==
    /\ o \in V3
    /\ O25[o] = O12

O7 ==
    \A o \in Object :
        L2PendingTarget(o) ~> ~L2PendingTarget(o)

O20 == O15 /\ [][O16]_O14 /\ O7

=============================================================================
