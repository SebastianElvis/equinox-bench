---- MODULE Probe ----
EXTENDS Solution

SumOK == O7([c \in O1 |-> V1[c].meetings], O1) = 2 * V3

BoundOK == /\ V3 \in 0 .. N
           /\ (V2 # O6 => V3 < N)
           /\ \A c \in O1 : V1[c].meetings <= N

\* Negated reachability probes: each of these must be VIOLATED.
NoAllFaded  == \E c \in O1 : V1[c].color # O4
NoFullCount == V3 < N
NoWaiter    == V2 = O6
====
