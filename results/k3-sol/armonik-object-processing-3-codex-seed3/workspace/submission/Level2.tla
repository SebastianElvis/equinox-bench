------------------------------- MODULE Level2 -------------------------------
CONSTANTS Object, O8, O9, O12, O13

VARIABLES V2, V3

vars == <<V2, V3>>

Unknown    == {x \in Object : V2[x] = O13}
Registered == {x \in Object : V2[x] = O12}
Completed  == {x \in Object : V2[x] = O9}
Aborted    == {x \in Object : V2[x] = O8}

Init ==
    /\ V2 = [x \in Object |-> O13]
    /\ V3 = {}

A5(O) ==
    /\ O \in (SUBSET Unknown \ {{}})
    /\ V2' = [x \in Object |-> IF x \in O THEN O12 ELSE V2[x]]
    /\ UNCHANGED V3

A6(O) ==
    /\ O \in (SUBSET (Registered \cup Completed \cup Aborted) \ {{}})
    /\ V3' = V3 \cup O
    /\ UNCHANGED V2

A8(O) ==
    /\ O \in (SUBSET V3 \ {{}})
    /\ V3' = V3 \ O
    /\ UNCHANGED V2

A2(O) ==
    /\ O \in (SUBSET Registered \ {{}})
    /\ V2' = [x \in Object |-> IF x \in O THEN O9 ELSE V2[x]]
    /\ UNCHANGED V3

A1(O) ==
    /\ O \in (SUBSET Registered \ {{}})
    /\ V2' = [x \in Object |-> IF x \in O THEN O8 ELSE V2[x]]
    /\ UNCHANGED V3

A7 ==
    /\ V3 \subseteq (Completed \cup Aborted)
    /\ UNCHANGED vars

Next ==
    \/ A7
    \/ \E O \in (SUBSET Object \ {{}}) :
          \/ A5(O)
          \/ A6(O)
          \/ A8(O)
          \/ A2(O)
          \/ A1(O)

Fairness ==
    \A x \in Object :
        /\ WF_vars(A2({x}) /\ x \in V3)
        /\ WF_vars(A1({x}) /\ x \in V3)

Spec == Init /\ [][Next]_vars /\ Fairness

=============================================================================
