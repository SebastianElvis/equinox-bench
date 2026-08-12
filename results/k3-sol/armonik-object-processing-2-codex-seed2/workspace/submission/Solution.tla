------------------------------ MODULE Solution ------------------------------
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

OP2Assumptions == IsDenumerableSet(Object)

ASSUME OP2Assumptions

VARIABLES V1, V2

vars == <<V1, V2>>

\* Object states at level 2.
O10 == "unknown"
O9  == "registered"
O6  == "completed"
O5  == "aborted"

\* The abstract final state at level 1.
O4 == "finalized"

\* Sets derived from the level-2 state.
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

LOCAL Nonempty(O) == O # {}

A3(O) ==
    /\ Nonempty(O)
    /\ O \subseteq O19
    /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
    /\ UNCHANGED V2

A4(O) ==
    /\ Nonempty(O)
    /\ O \subseteq (O17 \cup O2 \cup O1)
    /\ V2' = V2 \cup O
    /\ UNCHANGED V1

A6(O) ==
    /\ Nonempty(O)
    /\ O \subseteq V2
    /\ V2' = V2 \ O
    /\ UNCHANGED V1

A2(O) ==
    /\ Nonempty(O)
    /\ O \subseteq O17
    /\ V1' = [o \in Object |-> IF o \in O THEN O6 ELSE V1[o]]
    /\ UNCHANGED V2

A1(O) ==
    /\ Nonempty(O)
    /\ O \subseteq O17
    /\ V1' = [o \in Object |-> IF o \in O THEN O5 ELSE V1[o]]
    /\ UNCHANGED V2

A5 ==
    /\ V2 \subseteq (O2 \cup O1)
    /\ UNCHANGED vars

Next ==
    \/ \E O \in SUBSET Object :
          \/ A3(O)
          \/ A4(O)
          \/ A6(O)
          \/ A2(O)
          \/ A1(O)
    \/ A5

O3 ==
    \A o \in Object :
        /\ WF_vars(A2({o}) /\ o \in V2)
        /\ WF_vars(A1({o}) /\ o \in V2)

Spec == Init /\ [][Next]_vars /\ O3

\* Each explicit final outcome is permanent.
O14 == [][(O2 \subseteq O2') /\ (O1 \subseteq O1')]_vars

\* Project the two level-2 final states to the level-1 final state.
O20 ==
    [o \in Object |->
        IF V1[o] \in {O6, O5} THEN O4 ELSE V1[o]]

\* Public level-1 support operators.
O7  == {o \in Object : O20[o] = O4}
O8  == O20 \in [Object -> {O10, O9, O4}] /\ V2 \subseteq Object
O11 == <<O20, V2>>

O12 ==
    /\ O20 = [o \in Object |-> O10]
    /\ V2 = {}

LOCAL L1Register(O) ==
    /\ Nonempty(O)
    /\ O \subseteq {o \in Object : O20[o] = O10}
    /\ O20' = [o \in Object |-> IF o \in O THEN O9 ELSE O20[o]]
    /\ UNCHANGED V2

LOCAL L1Target(O) ==
    /\ Nonempty(O)
    /\ O \subseteq {o \in Object : O20[o] \in {O9, O4}}
    /\ V2' = V2 \cup O
    /\ UNCHANGED O20

LOCAL L1Untarget(O) ==
    /\ Nonempty(O)
    /\ O \subseteq V2
    /\ V2' = V2 \ O
    /\ UNCHANGED O20

LOCAL L1Finalize(O) ==
    /\ Nonempty(O)
    /\ O \subseteq {o \in Object : O20[o] = O9}
    /\ O20' = [o \in Object |-> IF o \in O THEN O4 ELSE O20[o]]
    /\ UNCHANGED V2

LOCAL L1Done ==
    /\ V2 \subseteq O7
    /\ UNCHANGED O11

O13 ==
    \/ \E O \in SUBSET Object :
          \/ L1Register(O)
          \/ L1Target(O)
          \/ L1Untarget(O)
          \/ L1Finalize(O)
    \/ L1Done

O15 ==
    \A o \in Object :
        (o \in V2 /\ O20[o] = O9)
            ~> (o \notin V2 \/ O20[o] = O4)

\* The level-1 specification evaluated through the projection.
O16 == O12 /\ [][O13]_O11 /\ O15

=============================================================================
