---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* An abstract lock (binary semaphore) repeatedly used by processes 1 and   *)
(* 2.  V1 is the lock: 1 means available, 0 means held.  V2 is the control  *)
(* state of each process: "l0" noncritical, "l1" acquiring, "cs" critical,  *)
(* "l2" unlocking.                                                         *)
(***************************************************************************)
EXTENDS Naturals

ProcSet == {1, 2}

VARIABLES V1, V2

O2 == << V1, V2 >>

Init == /\ V1 = 1
        /\ V2 = [self \in ProcSet |-> "l0"]

(* Noncritical work: move to the acquiring control, lock untouched. *)
A2(self) == /\ V2[self] = "l0"
            /\ V2' = [V2 EXCEPT ![self] = "l1"]
            /\ UNCHANGED V1

(* Acquisition: atomically wait for availability and take the lock. *)
A3(self) == /\ V2[self] = "l1"
            /\ V1 = 1
            /\ V1' = 0
            /\ V2' = [V2 EXCEPT ![self] = "cs"]

(* Critical step: move to the unlocking control, lock untouched. *)
A1(self) == /\ V2[self] = "cs"
            /\ V2' = [V2 EXCEPT ![self] = "l2"]
            /\ UNCHANGED V1

(* Unlock: atomically restore availability and return to noncritical. *)
A4(self) == /\ V2[self] = "l2"
            /\ V1' = 1
            /\ V2' = [V2 EXCEPT ![self] = "l0"]

A5(self) == A2(self) \/ A3(self) \/ A1(self) \/ A4(self)

Next == \E self \in ProcSet : A5(self)

Spec == Init /\ [][Next]_O2

(* Domains of the lock and of the control states. *)
O3 == /\ V1 \in {0, 1}
      /\ V2 \in [ProcSet -> {"l0", "l1", "cs", "l2"}]

(* Process i holds the lock: it is in the critical or the unlocking control. *)
O4(i) == V2[i] \in {"cs", "l2"}

(* Mutual exclusion, and the lock is held whenever some process holds it. *)
O1 == /\ \A i, j \in ProcSet : (O4(i) /\ O4(j)) => (i = j)
      /\ (\E i \in ProcSet : O4(i)) => (V1 = 0)

=========================================================================
