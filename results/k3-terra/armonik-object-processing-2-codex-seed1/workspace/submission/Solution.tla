------------------------------ MODULE Solution ------------------------------
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

VARIABLES V1, V2

vars == <<V1, V2>>

\* This model uses these level-2 state values.
O10 == "unknown"
O9  == "registered"
O6  == "completed"
O5  == "aborted"

\* Level 1 uses this finalized state.
O4 == "finalized"

OP2Assumptions == IsDenumerableSet(Object)

ASSUME OP2Assumptions

O19 == {o \in Object : V1[o] = O10}
O17 == {o \in Object : V1[o] = O9}
O2  == {o \in Object : V1[o] = O6}
O1  == {o \in Object : V1[o] = O5}

O18 ==
    /\ V1 \in [Object -> {O10, O9, O6, O5}]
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
    /\ O \subseteq (O17 \cup O2 \cup O1) \ V2
    /\ UNCHANGED V1
    /\ V2' = V2 \cup O

A6(O) ==
    /\ O # {}
    /\ O \subseteq V2
    /\ UNCHANGED V1
    /\ V2' = V2 \ O

A2(O) ==
    /\ O # {}
    /\ O \subseteq (O17 \cap V2)
    /\ V1' = [o \in Object |-> IF o \in O THEN O6 ELSE V1[o]]
    /\ UNCHANGED V2

A1(O) ==
    /\ O # {}
    /\ O \subseteq (O17 \cap V2)
    /\ V1' = [o \in Object |-> IF o \in O THEN O5 ELSE V1[o]]
    /\ UNCHANGED V2

A5 ==
    /\ V2 \subseteq (O2 \cup O1)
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
        /\ WF_vars(A2({o}))
        /\ WF_vars(A1({o}))

Spec == Init /\ [][Next]_vars /\ O3

\* A terminal outcome stays unchanged after a transition.
O14 ==
    [](/\ O2 \subseteq O2'
       /\ O1 \subseteq O1')

\* These definitions give the level-1 state and transitions.
\* O20 gives the refinement state. Its first component combines the two
\* level-2 terminal outcomes. Its second component is the same target set.
O7 == [o \in Object |-> IF V1[o] \in {O6, O5} THEN O4 ELSE V1[o]]
O8 == V2
O20 == <<O7, O8>>

O11 ==
    /\ O7 \in [Object -> {O10, O9, O4}]
    /\ O8 \subseteq Object

O12 ==
    /\ O7 = [o \in Object |-> O10]
    /\ O8 = {}

L1Register(O) ==
    /\ O # {}
    /\ O \subseteq {o \in Object : O7[o] = O10}
    /\ O7' = [o \in Object |-> IF o \in O THEN O9 ELSE O7[o]]
    /\ UNCHANGED O8

L1Target(O) ==
    /\ O # {}
    /\ O \subseteq ({o \in Object : O7[o] \in {O9, O4}} \ O8)
    /\ UNCHANGED O7
    /\ O8' = O8 \cup O

L1Untarget(O) ==
    /\ O # {}
    /\ O \subseteq O8
    /\ UNCHANGED O7
    /\ O8' = O8 \ O

L1Finalize(O) ==
    /\ O # {}
    /\ O \subseteq {o \in Object : O7[o] = O9} \cap O8
    /\ O7' = [o \in Object |-> IF o \in O THEN O4 ELSE O7[o]]
    /\ UNCHANGED O8

L1A5 ==
    /\ O8 \subseteq {o \in Object : O7[o] = O4}
    /\ UNCHANGED O20

O13 ==
    \/ \E O \in SUBSET Object : L1Register(O)
    \/ \E O \in SUBSET Object : L1Target(O)
    \/ \E O \in SUBSET Object : L1Untarget(O)
    \/ \E O \in SUBSET Object : L1Finalize(O)
    \/ L1A5

L1Fairness ==
    \A o \in Object : WF_O20(L1Finalize({o}))

O15 == O12 /\ [][O13]_O20 /\ L1Fairness

O16 == O15

=============================================================================
