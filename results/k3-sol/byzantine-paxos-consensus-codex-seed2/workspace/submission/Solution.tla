------------------------------ MODULE Solution ------------------------------
EXTENDS FiniteSets

CONSTANT Value

VARIABLE V1

Init ==
    V1 = {}

Next ==
    /\ V1 = {}
    /\ \E value \in Value : V1' = {value}

Spec ==
    Init /\ [][Next]_V1

O4 ==
    /\ V1 \in SUBSET Value
    /\ IsFiniteSet(V1)

O1 ==
    /\ O4
    /\ Cardinality(V1) \in {0, 1}

O2 ==
    Spec /\ WF_V1(Next)

O3 ==
    <> (V1 # {})

=============================================================================
