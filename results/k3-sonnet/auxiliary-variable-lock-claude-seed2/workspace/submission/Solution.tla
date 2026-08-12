---------------------------- MODULE Solution ----------------------------
(* Two fixed processes, 1 and 2, repeatedly acquire and release an abstract
   mutual-exclusion lock. *)
EXTENDS Naturals

Procs == {1, 2}
Controls == {"l0", "l1", "cs", "l2"}

VARIABLES V1, V2

O2 == <<V1, V2>>

Init ==
  /\ V1 = 1
  /\ V2 = [self \in Procs |-> "l0"]

A2(self) ==
  /\ V2[self] = "l0"
  /\ V2' = [V2 EXCEPT ![self] = "l1"]
  /\ UNCHANGED V1

A3(self) ==
  /\ V2[self] = "l1"
  /\ V1 = 1
  /\ V1' = 0
  /\ V2' = [V2 EXCEPT ![self] = "cs"]

A1(self) ==
  /\ V2[self] = "cs"
  /\ V2' = [V2 EXCEPT ![self] = "l2"]
  /\ UNCHANGED V1

A4(self) ==
  /\ V2[self] = "l2"
  /\ V1' = 1
  /\ V2' = [V2 EXCEPT ![self] = "l0"]

A5(self) == A1(self) \/ A2(self) \/ A3(self) \/ A4(self)

Next == \E self \in Procs : A5(self)

Spec == Init /\ [][Next]_O2

O3 == /\ V1 \in {0, 1}
      /\ V2 \in [Procs -> Controls]

O4(i) == V2[i] \in {"cs", "l2"}

O1 == /\ \A i, j \in Procs : (i # j /\ O4(i) /\ O4(j)) => FALSE
      /\ (\E i \in Procs : O4(i)) => V1 = 0

=============================================================================
