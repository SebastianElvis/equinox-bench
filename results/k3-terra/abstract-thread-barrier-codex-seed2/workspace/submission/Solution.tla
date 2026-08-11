---------------- MODULE Solution ----------------
EXTENDS Naturals

CONSTANT N

VARIABLE V1

Proc == 1..N
BarrierLocations == {"b0", "b1"}
vars == <<V1>>

Init ==
    /\ N \in Nat \ {0}
    /\ V1 = [self \in Proc |-> "b0"]

A1(self) ==
    /\ self \in Proc
    /\ V1[self] = "b0"
    /\ V1' = [V1 EXCEPT ![self] = "b1"]

A2 ==
    /\ \A self \in Proc : V1[self] = "b1"
    /\ V1' = [self \in Proc |-> "b0"]

Next ==
    \/ (\E self \in Proc : A1(self))
    \/ A2

Spec == Init /\ [][Next]_vars

\* A barrier release can change a waiting process to outside only after all
\* processes wait at the barrier.
O1 ==
    [](
        \A self \in Proc :
            (V1[self] = "b1" /\ V1'[self] = "b0") =>
                (\A other \in Proc : V1[other] = "b1")
    )

O2 == \A self \in Proc : V1[self] \in BarrierLocations

O3 == V1 \in [Proc -> BarrierLocations]

=================================================
