-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* An abstract reusable barrier for N processes.  Each process is either   *)
(* outside the barrier ("b0") or waiting at the barrier ("b1").  A process *)
(* may arrive at the barrier at any time; the barrier releases only when   *)
(* every process has arrived, and it then releases all of them at once, so *)
(* that the next phase can begin.                                          *)
(***************************************************************************)
EXTENDS Naturals

CONSTANT N

ASSUME N \in Nat \ {0}

VARIABLE V1

vars == << V1 >>

(* The process identifiers. *)
O2 == 1 .. N

(* The two barrier control locations. *)
Locations == {"b0", "b1"}

Init == V1 = [self \in O2 |-> "b0"]

(* Process self arrives at the barrier. *)
A1(self) == /\ V1[self] = "b0"
            /\ V1' = [V1 EXCEPT ![self] = "b1"]

(* Once every process waits at the barrier, all of them are released       *)
(* simultaneously and start the next phase outside the barrier.            *)
A2 == /\ \A i \in O2 : V1[i] = "b1"
      /\ V1' = [i \in O2 |-> "b0"]

Next == \/ \E self \in O2 : A1(self)
        \/ A2

Spec == Init /\ [][Next]_vars

(***************************************************************************)
(* Type correctness: every control value is one of the two barrier         *)
(* locations.                                                              *)
(***************************************************************************)
O3 == V1 \in [O2 -> Locations]

(***************************************************************************)
(* Barrier safety: a process waiting at the barrier cannot leave it while  *)
(* some other process has not yet reached the barrier.                     *)
(***************************************************************************)
O1 == [][ \A i \in O2 :
             (V1[i] = "b1" /\ V1'[i] = "b0") => (\A j \in O2 : V1[j] = "b1") ]_vars

=================================================================================
