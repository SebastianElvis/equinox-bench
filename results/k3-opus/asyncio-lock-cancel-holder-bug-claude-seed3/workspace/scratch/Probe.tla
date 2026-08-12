-------------------------------- MODULE Probe --------------------------------
\* Scratch probes, not part of the submitted package.
EXTENDS Solution

Range(s) == {s[i] : i \in DOMAIN s}

\* expected to hold
P1 == ~(\E t \in Tasks : V2[t] = wakeup /\ V1 = locked)
P2 == \A t \in Tasks : V2[t] = acquired => t \notin Range(V3)
P6 == \A i, j \in DOMAIN V3 : (i # j) => V3[i] # V3[j]

\* expected to be violated (positive reachability)
P3 == ~(\E t \in Tasks : V2[t] = wakeup)
P4 == ~(/\ V1 = locked
        /\ \A t \in Tasks : V2[t] # acquired
        /\ \E t \in Tasks : V2[t] = waiting)
P5 == ~(\A t \in Tasks : V2[t] = done)
P7 == ~(/\ V1 = unlocked
        /\ Len(V3) > 0
        /\ \A t \in Tasks : V2[t] \notin {running, acquired, wakeup})
==============================================================================
