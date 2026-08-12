---------------------------- MODULE Probe ----------------------------
EXTENDS Naturals

VARIABLES V2, V1

O2 == << V2, V1 >>

Init == /\ V1 = 1
        /\ V2 = [self \in {1, 2} |-> "l0"]

A2(self) == /\ V2[self] = "l0"
            /\ V2' = [V2 EXCEPT ![self] = "l1"]
            /\ V1' = V1

A3(self) == /\ V2[self] = "l1"
            /\ V1 = 1
            /\ V1' = 0
            /\ V2' = [V2 EXCEPT ![self] = "cs"]

A1(self) == /\ V2[self] = "cs"
            /\ V2' = [V2 EXCEPT ![self] = "l2"]
            /\ V1' = V1

A4(self) == /\ V2[self] = "l2"
            /\ V1' = 1
            /\ V2' = [V2 EXCEPT ![self] = "l0"]

A5(self) == A2(self) \/ A3(self) \/ A1(self) \/ A4(self)

Next == \E self \in {1, 2} : A5(self)

Spec == Init /\ [][Next]_O2

\* Probes: each should be violated, showing the situation is reachable.
P1 == ~ (V2[1] = "l1" /\ V2[2] = "l1")
P2 == ~ (V2[1] = "cs" /\ V2[2] = "l1" /\ V1 = 0)
P3 == ~ (V2[2] = "l2")
P4 == ~ (V2[1] = "l0" /\ V2[2] = "cs")
=========================================================================
