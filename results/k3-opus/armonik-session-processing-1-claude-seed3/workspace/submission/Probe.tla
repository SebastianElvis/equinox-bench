---------------------------------- MODULE Probe ----------------------------------
EXTENDS Solution

\* Scratch probe: the resume fairness must be what makes O7 hold, and the
\* whole lifecycle pipeline must be reachable.
SpecNoFair == Init /\ [][Next]_vars

NotAllDeleted == \E x \in Session : V1[x] # O12

==================================================================================
