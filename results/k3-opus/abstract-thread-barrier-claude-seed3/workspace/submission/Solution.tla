---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* An abstract reusable barrier for N processes.  Each process is at one    *)
(* of two control locations: "b0" (outside the barrier) or "b1" (waiting    *)
(* at the barrier).  A process may arrive at the barrier at any time; the   *)
(* barrier is released only once every process has arrived, and the release *)
(* moves all processes back to "b0" simultaneously, so the barrier can be   *)
(* reused for the next phase.                                              *)
(***************************************************************************)
EXTENDS Naturals

CONSTANT N

ASSUME NAssumption == N \in Nat \ {0}

VARIABLE V1

(* The state tuple, used for stuttering. *)
O2 == << V1 >>
vars == O2

(* The process identifiers. *)
ProcSet == 1..N

(* The two barrier control locations. *)
Locations == {"b0", "b1"}

Init == V1 = [self \in ProcSet |-> "b0"]

(*************************************************************************)
(* A1(self): process self arrives at the barrier.                        *)
(*************************************************************************)
A1(self) == /\ V1[self] = "b0"
            /\ V1' = [V1 EXCEPT ![self] = "b1"]

(*************************************************************************)
(* A2: the barrier is released.  Enabled only when every process waits    *)
(* at "b1"; all processes move back to "b0" together.                     *)
(*************************************************************************)
A2 == /\ \A p \in ProcSet : V1[p] = "b1"
      /\ V1' = [p \in ProcSet |-> "b0"]

Next == \/ \E self \in ProcSet : A1(self)
        \/ A2

(* No fairness: stuttering is permitted and nothing is required to occur. *)
Spec == Init /\ [][Next]_vars

(*************************************************************************)
(* O3: type correctness -- every control value is a barrier location.     *)
(*************************************************************************)
O3 == V1 \in [ProcSet -> Locations]

(*************************************************************************)
(* O1: barrier safety -- a process waiting at the barrier cannot leave it *)
(* unless every other process has also reached the barrier.               *)
(*************************************************************************)
O1 == [][ \A i \in ProcSet :
             (V1[i] = "b1" /\ V1'[i] = "b0")
                => (\A j \in ProcSet : V1[j] = "b1") ]_vars

=========================================================================
