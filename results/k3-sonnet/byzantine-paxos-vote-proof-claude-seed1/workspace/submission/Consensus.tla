---------------------------- MODULE Consensus ----------------------------
(* Abstract single-decree consensus specification used as the refinement
   target for the ballot-based voting layer. *)
CONSTANT Value

VARIABLE chosen

Init == chosen = {}

Next ==
  /\ chosen = {}
  /\ \E v \in Value : chosen' = {v}

Spec == Init /\ [][Next]_chosen

TypeOK == chosen \subseteq Value

Consistent == \A v1, v2 \in chosen : v1 = v2

============================================================================
