---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* An abstract reusable barrier for N processes.  Every process advances   *)
(* from location "b0" (outside the barrier) to "b1" (waiting at the        *)
(* barrier) via A1.  Once every process has reached "b1", the nullary      *)
(* action A2 releases all of them back to "b0" simultaneously so the next  *)
(* phase can begin.                                                        *)
(***************************************************************************)
EXTENDS Naturals

CONSTANT N

VARIABLE V1

ProcSet == 1..N

ASSUME N \in Nat \ {0}

Init == V1 = [i \in ProcSet |-> "b0"]

A1(self) == /\ V1[self] = "b0"
            /\ V1' = [V1 EXCEPT ![self] = "b1"]

\* O2 holds exactly when every process is currently waiting at the barrier.
O2 == \A i \in ProcSet : V1[i] = "b1"

A2 == /\ O2
      /\ V1' = [i \in ProcSet |-> "b0"]

Next == (\E self \in ProcSet : A1(self)) \/ A2

Spec == Init /\ [][Next]_V1

-----------------------------------------------------------------------------
\* Typing property: every process is at one of the two barrier locations.
O1 == V1 \in [ProcSet -> {"b0", "b1"}]

\* Barrier safety property: a process cannot leave the barrier (via A2)
\* while any other process is still outside it.
O3 == (\E i \in ProcSet : V1[i] = "b0") => ~ENABLED A2

=============================================================================
