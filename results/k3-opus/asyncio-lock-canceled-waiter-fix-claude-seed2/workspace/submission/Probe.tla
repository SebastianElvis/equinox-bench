---------------------------- MODULE Probe ----------------------------
EXTENDS Solution

\* Negations of behaviors that must be reachable; a violation is good news.
Crux == ~(/\ V1 = unlocked
          /\ NoWakeupPending
          /\ Len(V3) > 0
          /\ AllWaitersCanceled
          /\ \E t \in Tasks : V2[t] = running)

SawWakeup == \A t \in Tasks : V2[t] # wakeup

SawQueue == Len(V3) < 2
======================================================================
