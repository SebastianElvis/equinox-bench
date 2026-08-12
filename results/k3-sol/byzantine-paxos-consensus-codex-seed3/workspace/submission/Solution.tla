------------------------------ MODULE Solution ------------------------------
EXTENDS FiniteSets, Naturals

CONSTANT Value

VARIABLE V1

vars == <<V1>>

Init ==
    V1 = {}

Next ==
    /\ V1 = {}
    /\ \E v \in Value : V1' = {v}

Spec ==
    Init /\ [][Next]_vars

O4 ==
    /\ V1 \subseteq Value
    /\ IsFiniteSet(V1)

O1 ==
    /\ O4
    /\ Cardinality(V1) <= 1

O2 ==
    Spec /\ WF_vars(Next)

O3 ==
    <> (V1 # {})

=============================================================================
