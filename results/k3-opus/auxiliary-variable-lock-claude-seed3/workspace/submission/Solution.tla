---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* An abstract lock (binary semaphore) used repeatedly by processes 1 and  *)
(* 2.  V1 = 1 means the lock is available, V1 = 0 means it is held.  V2    *)
(* is the control state of each process: "l0" noncritical, "l1" acquiring, *)
(* "cs" critical, "l2" unlocking.                                          *)
(***************************************************************************)
EXTENDS Naturals

VARIABLES V2, V1

O2 == << V2, V1 >>

Init == /\ V1 = 1
        /\ V2 = [self \in {1, 2} |-> "l0"]

(* Noncritical work completes; the process starts acquiring the lock. *)
A2(self) == /\ V2[self] = "l0"
            /\ V2' = [V2 EXCEPT ![self] = "l1"]
            /\ V1' = V1

(* Atomic acquisition: wait for the lock to be available, then take it. *)
A3(self) == /\ V2[self] = "l1"
            /\ V1 = 1
            /\ V1' = 0
            /\ V2' = [V2 EXCEPT ![self] = "cs"]

(* A step of the critical control; the process moves on to unlocking. *)
A1(self) == /\ V2[self] = "cs"
            /\ V2' = [V2 EXCEPT ![self] = "l2"]
            /\ V1' = V1

(* Atomic release: the lock becomes available again. *)
A4(self) == /\ V2[self] = "l2"
            /\ V1' = 1
            /\ V2' = [V2 EXCEPT ![self] = "l0"]

A5(self) == A2(self) \/ A3(self) \/ A1(self) \/ A4(self)

Next == \E self \in {1, 2} : A5(self)

Spec == Init /\ [][Next]_O2

(* Type correctness of the lock and of the control states. *)
O3 == /\ V1 \in {0, 1}
      /\ V2 \in [{1, 2} -> {"l0", "l1", "cs", "l2"}]

(* Process i holds the lock: it is in the critical or the unlock control. *)
O4(i) == V2[i] \in {"cs", "l2"}

(* Mutual exclusion, plus: whenever some process holds the lock, the lock  *)
(* is held (V1 = 0).                                                       *)
O1 == /\ \A i \in {1, 2}, j \in {1, 2} :
            (i # j) => ~ (O4(i) /\ O4(j))
      /\ (\E i \in {1, 2} : O4(i)) => (V1 = 0)

=========================================================================
