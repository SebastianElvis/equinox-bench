------------------------------ MODULE Probe2 ------------------------------
(* Coverage witness: does one behaviour exercise every lifecycle action,
   including a step that changes two tasks at once? *)
EXTENDS Solution

VARIABLE fired

pvars == << V1, fired >>

Interesting == { <<O33,O28>>, <<O28,O30>>, <<O28,O27>>, <<O30,O27>>,
                 <<O30,O21>>, <<O21,O30>>, <<O21,O27>>, <<O27,O25>>,
                 <<"multi","multi">> }

PInit == Init /\ fired = {}

PNext ==
  /\ Next
  /\ fired' = fired
              \cup { <<V1[t], V1'[t]>> : t \in Task }
              \cup (IF \E a, b \in Task : a # b /\ V1[a] # V1'[a] /\ V1[b] # V1'[b]
                      THEN {<<"multi","multi">>} ELSE {})

PSpec == PInit /\ [][PNext]_pvars

NotAllFired == ~ (Interesting \subseteq fired)
==========================================================================
