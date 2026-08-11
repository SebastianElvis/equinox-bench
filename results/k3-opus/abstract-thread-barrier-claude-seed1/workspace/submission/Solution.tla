---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* An abstract reusable barrier for N processes.                           *)
(*                                                                         *)
(* Each process sits at one of two control locations: "b0" (outside the    *)
(* barrier, doing the work of the current phase) and "b1" (waiting at the  *)
(* barrier).  A process reaches the barrier on its own (action A1); the    *)
(* barrier releases every process at once, and only once all of them have  *)
(* arrived (action A2).  Processes synchronize solely through their        *)
(* control locations: there are no messages and no data values.            *)
(***************************************************************************)
EXTENDS Naturals

CONSTANT N                      \* number of processes

ASSUME N \in Nat /\ N > 0

VARIABLE V1                     \* V1[self] is the control location of process self

O2 == 1..N                      \* the set of process identifiers

(***************************************************************************)
(* Initially every process is outside the barrier.                         *)
(***************************************************************************)
Init == V1 = [self \in O2 |-> "b0"]

(***************************************************************************)
(* Process self reaches the barrier.                                       *)
(***************************************************************************)
A1(self) == /\ V1[self] = "b0"
            /\ V1' = [V1 EXCEPT ![self] = "b1"]

(***************************************************************************)
(* The barrier releases: enabled only when every process is waiting at the *)
(* barrier, and it moves all of them back to "b0" simultaneously so that   *)
(* the next phase can begin.  There are no partial releases.               *)
(***************************************************************************)
A2 == /\ \A self \in O2 : V1[self] = "b1"
      /\ V1' = [self \in O2 |-> "b0"]

Next == \/ \E self \in O2 : A1(self)
        \/ A2

(***************************************************************************)
(* Stuttering is permitted and no fairness is imposed.                     *)
(***************************************************************************)
Spec == Init /\ [][Next]_V1

(***************************************************************************)
(* Typing: every control value is one of the two barrier locations.        *)
(***************************************************************************)
O3 == V1 \in [O2 -> {"b0", "b1"}]

(***************************************************************************)
(* Barrier safety: a process waiting at the barrier cannot leave it while  *)
(* any other process still remains outside the barrier.  Hence whenever    *)
(* some process steps from "b1" back to "b0", every process was waiting at *)
(* the barrier when that step was taken.                                   *)
(***************************************************************************)
O1 == [][ \A self \in O2 :
             (V1[self] = "b1" /\ V1'[self] = "b0")
                 => (\A other \in O2 : V1[other] = "b1") ]_V1

=============================================================================
