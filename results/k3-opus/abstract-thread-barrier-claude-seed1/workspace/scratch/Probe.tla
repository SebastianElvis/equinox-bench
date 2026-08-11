---------------------------- MODULE Probe ----------------------------
\* Mutant of Solution: the barrier releases as soon as SOME process waits.
\* Used only to confirm that O1 detects an early barrier release.
EXTENDS Naturals

CONSTANT N

VARIABLE V1

O2 == 1..N

Init == V1 = [self \in O2 |-> "b0"]

A1(self) == /\ V1[self] = "b0"
            /\ V1' = [V1 EXCEPT ![self] = "b1"]

A2 == /\ \E self \in O2 : V1[self] = "b1"
      /\ V1' = [self \in O2 |-> "b0"]

Next == \/ \E self \in O2 : A1(self)
        \/ A2

Spec == Init /\ [][Next]_V1

O3 == V1 \in [O2 -> {"b0", "b1"}]

O1 == [][ \A self \in O2 :
             (V1[self] = "b1" /\ V1'[self] = "b0")
                 => (\A other \in O2 : V1[other] = "b1") ]_V1

=============================================================================
