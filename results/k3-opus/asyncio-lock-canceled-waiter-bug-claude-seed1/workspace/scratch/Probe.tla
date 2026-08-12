-------------------------------- MODULE Probe --------------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Tasks, running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V3, V1, V2

INSTANCE Solution

StaleDeadlockShape ==
    ~ ( /\ V1 = unlocked
        /\ Len(V3) > 0
        /\ \A i \in 1..Len(V3) : V2[V3[i]] = canceled
        /\ \E t \in Tasks : V2[t] = running )

AllWaitStuck ==
    ~ ( /\ V1 = unlocked
        /\ \A t \in Tasks : V2[t] \in {waiting, canceled}
        /\ \E t \in Tasks : V2[t] = waiting )

NoWakeupEver == ~ (\E t \in Tasks : V2[t] = wakeup)
NoDoneEver == ~ (\E t \in Tasks : V2[t] = done)
NoTwoWaiters == ~ (Len(V3) >= 2)
NoStaleAhead ==
    ~ ( \E i \in 1..Len(V3) : \E j \in 1..Len(V3) :
          /\ i < j
          /\ V2[V3[i]] = canceled
          /\ V2[V3[j]] = wakeup )
NoAllDone == ~ (\A t \in Tasks : V2[t] = done)
==============================================================================
