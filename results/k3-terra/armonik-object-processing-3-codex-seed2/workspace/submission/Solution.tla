---------------- MODULE Solution ----------------
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

VARIABLES V2, V3, V1

vars == <<V2, V3, V1>>

\* Lifecycle values.
O13 == "unknown"
O12 == "registered"
O9  == "completed"
O8  == "aborted"
O11 == "purged"

\* The complete lifecycle value set.
O7 == {O13, O12, O9, O8, O11}

\* Objects in each lifecycle state.
O24 == {o \in Object : V2[o] = O13}
O21 == {o \in Object : V2[o] = O12}
O2  == {o \in Object : V2[o] = O9}
O1  == {o \in Object : V2[o] = O8}
O19 == {o \in Object : V2[o] = O11}

\* These sets name the operation domains.
O10 == (O21 \cup O2 \cup O1) \ V1
O14 == O2 \cup O1 \cup O19
O15 == (O21 \cup O1 \cup O19) \ V1
O16 == O21 \cap V3

OP3Assumptions == IsDenumerableSet(Object)
ASSUME OP3Assumptions

O23 ==
    /\ V2 \in [Object -> O7]
    /\ V3 \subseteq Object
    /\ V1 \subseteq Object

Init ==
    /\ V2 = [o \in Object |-> O13]
    /\ V3 = {}
    /\ V1 = {}

A5(O) ==
    /\ O \in SUBSET Object
    /\ O # {}
    /\ O \subseteq O24
    /\ V2' = [o \in Object |-> IF o \in O THEN O12 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

A6(O) ==
    /\ O \in SUBSET Object
    /\ O # {}
    /\ O \subseteq O10
    /\ V3' = V3 \cup O
    /\ UNCHANGED <<V2, V1>>

A8(O) ==
    /\ O \in SUBSET Object
    /\ O # {}
    /\ O \subseteq V3 \ V1
    /\ V3' = V3 \ O
    /\ UNCHANGED <<V2, V1>>

A2(O) ==
    /\ O \in SUBSET Object
    /\ O # {}
    /\ O \subseteq (O21 \cap V3) \ V1
    /\ V2' = [o \in Object |-> IF o \in O THEN O9 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

A1(O) ==
    /\ O \in SUBSET Object
    /\ O # {}
    /\ O \subseteq (O21 \cap V3) \ V1
    /\ V2' = [o \in Object |-> IF o \in O THEN O8 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

A4(O) ==
    /\ O \in SUBSET Object
    /\ O # {}
    /\ O \subseteq O2
    /\ V2' = [o \in Object |-> IF o \in O THEN O11 ELSE V2[o]]
    /\ UNCHANGED <<V3, V1>>

A3(O) ==
    /\ O \in SUBSET Object
    /\ O # {}
    /\ O \subseteq O15
    /\ O \cap O16 = {}
    /\ V1' = V1 \cup O
    /\ UNCHANGED <<V2, V3>>

A7 ==
    /\ V3 \subseteq O14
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

\* A targeted registered object eventually gets one terminal outcome.
O6 ==
    \A o \in Object :
        /\ WF_vars(A2({o}))
        /\ WF_vars(A1({o}))

Spec == Init /\ [][Next]_vars /\ O6

\* State safety properties.
O5 == V1 \cap O24 = {}

O22 == V1 \cap O21 \cap V3 = {}

O3 ==
    /\ V1 \subseteq O21 \cup O1 \cup O19
    /\ V1 \cap O2 = {}

\* Terminal states cannot be replaced by a different outcome.
O17 ==
    [][\A o \in Object :
        V2[o] = O9 => V2'[o] \in {O9, O11}]_vars

O18 ==
    [][\A o \in Object :
        V2[o] = O8 => V2'[o] = O8]_vars

\* Delete keeps the lifecycle value and target membership fixed.
O4 ==
    [][\A o \in Object :
        o \in V1 =>
            /\ V2'[o] = V2[o]
            /\ (o \in V3') = (o \in V3)]_vars

\* This is the level-2 lifecycle value for each object.
O25 == [o \in Object |-> IF V2[o] = O11 THEN O9 ELSE V2[o]]

\* The projected values satisfy the level-2 lifecycle specification.
O20 ==
    Spec =>
        LET
            L2Init ==
                /\ O25 = [o \in Object |-> O13]
                /\ V3 = {}

            L2Registered == {o \in Object : O25[o] = O12}
            L2Completed == {o \in Object : O25[o] = O9}
            L2Aborted == {o \in Object : O25[o] = O8}

            L2Register(O) ==
                /\ O \in SUBSET Object
                /\ O # {}
                /\ O \subseteq {o \in Object : O25[o] = O13}
                /\ O25' = [o \in Object |-> IF o \in O THEN O12 ELSE O25[o]]
                /\ V3' = V3

            L2Target(O) ==
                /\ O \in SUBSET Object
                /\ O # {}
                /\ O \subseteq L2Registered \cup L2Completed \cup L2Aborted
                /\ O25' = O25
                /\ V3' = V3 \cup O

            L2Untarget(O) ==
                /\ O \in SUBSET Object
                /\ O # {}
                /\ O \subseteq V3
                /\ O25' = O25
                /\ V3' = V3 \ O

            L2Complete(O) ==
                /\ O \in SUBSET Object
                /\ O # {}
                /\ O \subseteq L2Registered \cap V3
                /\ O25' = [o \in Object |-> IF o \in O THEN O9 ELSE O25[o]]
                /\ V3' = V3

            L2Abort(O) ==
                /\ O \in SUBSET Object
                /\ O # {}
                /\ O \subseteq L2Registered \cap V3
                /\ O25' = [o \in Object |-> IF o \in O THEN O8 ELSE O25[o]]
                /\ V3' = V3

            L2Done ==
                /\ V3 \subseteq L2Completed \cup L2Aborted
                /\ UNCHANGED <<O25, V3>>

            L2Next ==
                \/ \E O \in SUBSET Object : L2Register(O)
                \/ \E O \in SUBSET Object : L2Target(O)
                \/ \E O \in SUBSET Object : L2Untarget(O)
                \/ \E O \in SUBSET Object : L2Complete(O)
                \/ \E O \in SUBSET Object : L2Abort(O)
                \/ L2Done
        IN
            /\ L2Init
            /\ [][L2Next]_<<O25, V3>>
            /\ \A o \in Object :
                /\ WF_<<O25, V3>>(L2Complete({o}))
                /\ WF_<<O25, V3>>(L2Abort({o}))

=============================================================================
