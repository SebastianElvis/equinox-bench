---------------------------- MODULE Probe ----------------------------
EXTENDS Solution

NoFair == Init /\ [][Next]_vars

Allowed ==
    {<<x, x>> : x \in O17} \cup
    { <<O16, O13>>, <<O13, O14>>, <<O14, O13>>, <<O13, O10>>, <<O14, O10>>,
      <<O13, O11>>, <<O14, O11>>, <<O10, O11>>, <<O11, O15>>, <<O15, O12>> }

LegalSteps == [][\A s \in Session : <<V1[s], V1'[s]>> \in Allowed]_vars

(* Every step changes at least one session, or is a stuttering step. *)
Nonempty == [][(V1' # V1) \/ (V1' = V1)]_vars

(* Witness queries: these invariants must FAIL, exhibiting reachability. *)
NoAllDeleted == ~(\A s \in Session : V1[s] = O12)
NoMixed == ~(\E a, b, c \in Session :
                /\ a # b /\ b # c /\ a # c
                /\ V1[a] = O14 /\ V1[b] = O10 /\ V1[c] = O15)
======================================================================
