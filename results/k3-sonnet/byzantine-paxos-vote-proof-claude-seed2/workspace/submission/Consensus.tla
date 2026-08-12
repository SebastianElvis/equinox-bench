---------------------------- MODULE Consensus ----------------------------
(* Abstract single-decree consensus specification. A set of chosen values *)
(* starts empty and may only grow by adding a value that agrees with any  *)
(* value already chosen, so at most one value is ever chosen.             *)

CONSTANT Value
VARIABLE chosen

Init == chosen = {}

Next == \E v \in Value :
          /\ \A w \in chosen : w = v
          /\ chosen' = chosen \cup {v}

Spec == Init /\ [][Next]_chosen

============================================================================
