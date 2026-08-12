----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals

CONSTANT N

ASSUME N \in Nat /\ N > 0

VARIABLE V1

vars == <<V1>>

Proc == 1..N

Init ==
    V1 = [self \in Proc |-> "b0"]

A1(self) ==
    /\ self \in Proc
    /\ V1[self] = "b0"
    /\ V1' = [V1 EXCEPT ![self] = "b1"]

A2 ==
    /\ \A self \in Proc : V1[self] = "b1"
    /\ V1' = [self \in Proc |-> "b0"]

Next ==
    (\E self \in Proc : A1(self)) \/ A2

Spec ==
    Init /\ [][Next]_vars

O2 ==
    \A self \in Proc :
        (V1[self] = "b1"
            /\ (\E other \in Proc : V1[other] = "b0"))
        => V1'[self] = "b1"

O1 == [][O2]_vars

O3 == V1 \in [Proc -> {"b0", "b1"}]

=============================================================================
