---------------------------------- MODULE Probe ----------------------------------
EXTENDS Solution

\* Each disjunct of O8 should be necessary: dropping one must yield a violation.
P1 == \A t \in Task : [](V1[t] = O28 => (<>[](V1[t] = O30) \/ <>[](V1[t] = O25)))
P2 == \A t \in Task : [](V1[t] = O28 => ([](V1[t] = O28) \/ <>[](V1[t] = O25)))
P3 == \A t \in Task : [](V1[t] = O28 => ([](V1[t] = O28) \/ <>[](V1[t] = O30)))

\* Without fairness the liveness properties must fail.
NoFairSpec == Init /\ [][Next]_vars
================================================================================
