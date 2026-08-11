----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals

CONSTANT N

VARIABLE V1

Processes == 1..N
Locations == {"b0", "b1"}
vars == <<V1>>

ASSUME N \in Nat /\ N > 0

Init ==
    V1 = [self \in Processes |-> "b0"]

A1(self) ==
    /\ self \in Processes
    /\ V1[self] = "b0"
    /\ V1' = [V1 EXCEPT ![self] = "b1"]

A2 ==
    /\ \A self \in Processes : V1[self] = "b1"
    /\ V1' = [self \in Processes |-> "b0"]

Next ==
    (\E self \in Processes : A1(self)) \/ A2

Spec ==
    Init /\ [][Next]_vars

O2 ==
    \A self \in Processes :
        (V1[self] = "b1"
            /\ \E other \in Processes : V1[other] = "b0")
        => V1'[self] = "b1"

O1 == [][O2]_vars

O3 == V1 \in [Processes -> Locations]

=============================================================================
