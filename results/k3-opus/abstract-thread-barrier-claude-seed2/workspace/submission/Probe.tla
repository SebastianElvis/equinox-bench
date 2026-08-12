---- MODULE Probe ----
(* Scratch probe module used for local checking only.  It adds no behaviour *)
(* to Solution; it merely re-checks the barrier invariants at small N.      *)
EXTENDS Solution

ProbeInv == O3 /\ (\A i \in O2 : V1[i] \in {"b0", "b1"})

====
