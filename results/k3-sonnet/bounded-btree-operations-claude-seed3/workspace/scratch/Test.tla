---- MODULE Test ----
EXTENDS Naturals
CONSTANTS NIL, Vals
VARIABLES x
vars == <<x>>
Init == x = "ok"
Next == x' = "ok"
Spec == Init /\ [][Next]_vars
Dom == Vals \cup {"ok","error"} \cup {NIL}
Inv == x \in Dom
====
