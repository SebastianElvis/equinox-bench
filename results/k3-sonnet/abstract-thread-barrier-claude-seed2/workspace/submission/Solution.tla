---------------------------- MODULE Solution ----------------------------
EXTENDS Naturals

CONSTANT N

ASSUME N \in Nat \ {0}

ProcSet == 1..N

VARIABLES V1

vars == <<V1>>

Init == V1 = [p \in ProcSet |-> "b0"]

\* A process arrives at the barrier.
A1(self) == /\ V1[self] = "b0"
            /\ V1' = [V1 EXCEPT ![self] = "b1"]

\* Once every process has arrived, all are released together.
A2 == /\ \A p \in ProcSet : V1[p] = "b1"
      /\ V1' = [p \in ProcSet |-> "b0"]

Next == (\E self \in ProcSet : A1(self)) \/ A2

Spec == Init /\ [][Next]_vars

\* O3: typing invariant -- every location is one of the two barrier states.
O3 == \A p \in ProcSet : V1[p] \in {"b0", "b1"}

\* O1: barrier safety -- a process can only return to "b0" (leave the
\* barrier) in a step where, in the prior state, every process was already
\* waiting at the barrier; no process ever leaves while another is outside.
O1 == \A self \in ProcSet :
        (V1[self] = "b1" /\ V1'[self] = "b0") =>
          (\A other \in ProcSet : V1[other] = "b1")

\* O2: the combined correctness invariant.
O2 == O3 /\ O1
=============================================================================
