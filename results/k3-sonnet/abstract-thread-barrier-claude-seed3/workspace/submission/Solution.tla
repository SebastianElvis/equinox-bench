---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* An abstract reusable barrier for N processes.  Every process must      *)
(* reach the barrier ("b1") before any process can leave it and start the *)
(* next phase ("b0" again).                                               *)
(***************************************************************************)
EXTENDS Naturals

CONSTANT N

Procs == 1..N

VARIABLES V1

vars == <<V1>>

Locs == {"b0", "b1"}

Init == V1 = [p \in Procs |-> "b0"]

(* Process self arrives at the barrier. *)
A1(self) == /\ V1[self] = "b0"
            /\ V1' = [V1 EXCEPT ![self] = "b1"]

(* Every process is released from the barrier at once, only once all of  *)
(* them have arrived.                                                     *)
A2 == /\ \A p \in Procs : V1[p] = "b1"
      /\ V1' = [p \in Procs |-> "b0"]

Next == (\E self \in Procs : A1(self)) \/ A2

Spec == Init /\ [][Next]_vars

-----------------------------------------------------------------------------
(* Properties *)

(* Typing: every process' control location is one of the two legal ones. *)
O1 == \A p \in Procs : V1[p] \in Locs

(* Barrier safety: the collective release action A2 -- the only action  *)
(* that can move a process from "b1" back to "b0" -- is enabled exactly *)
(* when every process is at the barrier.  Hence no process can leave    *)
(* the barrier while another process is still outside it.               *)
O2 == ENABLED A2 <=> (\A p \in Procs : V1[p] = "b1")

O3 == O1 /\ O2

=============================================================================
