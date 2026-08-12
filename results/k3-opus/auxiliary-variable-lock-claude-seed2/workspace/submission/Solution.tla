---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* An abstract lock used repeatedly by exactly the two processes 1 and 2.   *)
(*                                                                         *)
(* V1 is the lock: 1 means available, 0 means held.                        *)
(* V2 is the control state of each process:                               *)
(*   "l0" noncritical work, "l1" acquiring, "cs" critical, "l2" unlocking. *)
(***************************************************************************)
EXTENDS Naturals

VARIABLES V2, V1

O2 == << V2, V1 >>

Init == /\ V1 = 1
        /\ V2 = [self \in {1, 2} |-> "l0"]

(* Noncritical work finishes; move to acquisition, lock untouched. *)
A2(self) == /\ V2[self] = "l0"
            /\ V2' = [V2 EXCEPT ![self] = "l1"]
            /\ UNCHANGED V1

(* Atomic acquisition: wait for the lock to be available, take it. *)
A3(self) == /\ V2[self] = "l1"
            /\ V1 = 1
            /\ V1' = 0
            /\ V2' = [V2 EXCEPT ![self] = "cs"]

(* A critical step; move on to unlocking, lock untouched. *)
A1(self) == /\ V2[self] = "cs"
            /\ V2' = [V2 EXCEPT ![self] = "l2"]
            /\ UNCHANGED V1

(* Atomic unlock: make the lock available again, resume noncritical work. *)
A4(self) == /\ V2[self] = "l2"
            /\ V1' = 1
            /\ V2' = [V2 EXCEPT ![self] = "l0"]

A5(self) == A2(self) \/ A3(self) \/ A1(self) \/ A4(self)

Next == \E self \in {1, 2} : A5(self)

Spec == Init /\ [][Next]_O2

-----------------------------------------------------------------------------

(* Type correctness of the lock and of the control states. *)
O3 == /\ V1 \in {0, 1}
      /\ V2 \in [{1, 2} -> {"l0", "l1", "cs", "l2"}]

(* Process i holds the lock: it is in the critical or the unlocking control. *)
O4(i) == V2[i] \in {"cs", "l2"}

(* Mutual exclusion, plus: if some process is there then the lock is held. *)
O1 == /\ \A i \in {1, 2} : \A j \in {1, 2} :
            (i # j) => ~(O4(i) /\ O4(j))
      /\ \A i \in {1, 2} : O4(i) => (V1 = 0)

=============================================================================
