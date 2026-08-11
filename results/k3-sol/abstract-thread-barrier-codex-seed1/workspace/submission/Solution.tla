------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals

CONSTANT N

ASSUME N \in Nat /\ N > 0

VARIABLE V1

vars == <<V1>>

O2 == 1..N

Init ==
    V1 = [self \in O2 |-> "b0"]

A1(self) ==
    /\ self \in O2
    /\ V1[self] = "b0"
    /\ V1' = [V1 EXCEPT ![self] = "b1"]

A2 ==
    /\ \A self \in O2 : V1[self] = "b1"
    /\ V1' = [self \in O2 |-> "b0"]

Next ==
    (\E self \in O2 : A1(self)) \/ A2

Spec ==
    Init /\ [][Next]_vars

BarrierSafetyStep ==
    \A self \in O2 :
        (V1[self] = "b1" /\ \E other \in O2 : V1[other] = "b0")
            => V1'[self] = "b1"

O1 ==
    [][BarrierSafetyStep]_vars

O3 ==
    V1 \in [O2 -> {"b0", "b1"}]

=============================================================================
