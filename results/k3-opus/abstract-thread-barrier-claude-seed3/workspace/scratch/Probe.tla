---------------------------- MODULE Probe ----------------------------
(* Scratch probe: checks that O1 really discriminates a broken barrier,
   where a single process may leave on its own. *)
EXTENDS Naturals

CONSTANT N
VARIABLE V1
vars == << V1 >>
ProcSet == 1..N

Init == V1 = [self \in ProcSet |-> "b0"]
A1(self) == /\ V1[self] = "b0"
            /\ V1' = [V1 EXCEPT ![self] = "b1"]
Bad(self) == /\ V1[self] = "b1"
             /\ V1' = [V1 EXCEPT ![self] = "b0"]
Next == \E self \in ProcSet : A1(self) \/ Bad(self)
Spec == Init /\ [][Next]_vars

O3 == V1 \in [ProcSet -> {"b0", "b1"}]
O1 == [][ \A i \in ProcSet :
             (V1[i] = "b1" /\ V1'[i] = "b0")
                => (\A j \in ProcSet : V1[j] = "b1") ]_vars
=====================================================================
