------------------------------ MODULE Probe ------------------------------
EXTENDS Solution

Allowed == { <<O33,O33>>, <<O28,O28>>, <<O30,O30>>, <<O21,O21>>, <<O27,O27>>, <<O25,O25>>,
             <<O33,O28>>, <<O28,O30>>, <<O28,O27>>, <<O30,O27>>, <<O30,O21>>,
             <<O21,O30>>, <<O21,O27>>, <<O27,O25>> }

LegalSteps == [][ \A t \in Task : <<V1[t], V1'[t]>> \in Allowed ]_vars

\* negative probes: each should be VIOLATED (witnessing that the action occurs)
NoRegister == [][ \A t \in Task : ~(V1[t] = O33 /\ V1'[t] = O28) ]_vars
NoStage    == [][ \A t \in Task : ~(V1[t] = O28 /\ V1'[t] = O30) ]_vars
NoDiscardR == [][ \A t \in Task : ~(V1[t] = O28 /\ V1'[t] = O27) ]_vars
NoDiscardS == [][ \A t \in Task : ~(V1[t] = O30 /\ V1'[t] = O27) ]_vars
NoAssign   == [][ \A t \in Task : ~(V1[t] = O30 /\ V1'[t] = O21) ]_vars
NoRelease  == [][ \A t \in Task : ~(V1[t] = O21 /\ V1'[t] = O30) ]_vars
NoProcess  == [][ \A t \in Task : ~(V1[t] = O21 /\ V1'[t] = O27) ]_vars
NoFinalize == [][ \A t \in Task : ~(V1[t] = O27 /\ V1'[t] = O25) ]_vars
NoMulti    == [][ ~(\E a, b \in Task : a # b /\ V1[a] # V1'[a] /\ V1[b] # V1'[b]) ]_vars

\* weak-fairness variant of Spec: O5 and O7 should fail under it
WeakSpec == /\ Init
            /\ [][Next]_vars
            /\ \A t \in Task : WF_vars(A4({t})) /\ WF_vars(A3({t}))

\* no-fairness variant: O6 should fail under it
BareSpec == Init /\ [][Next]_vars

\* fairness must NOT force progress out of unknown / registered / staged:
\* both of these must fail under Spec
StallProbe  == \A t \in Task : <>(V1[t] = O25)
StagedProbe == \A t \in Task : (V1[t] = O30) ~> (V1[t] \in {O21, O27, O25})
==========================================================================
