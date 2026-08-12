---------------------------- MODULE Probe ----------------------------
EXTENDS Solution

\* Should hold: a queued waiter is never `running', `acquired' or `done'.
WaiterStatesOK == \A i \in 1..Len(V3) : V2[V3[i]] \in {waiting, wakeup, canceled}

\* Should hold: at most one task is marked for wakeup at any time.
AtMostOneWakeup ==
    \A t1, t2 \in Tasks : (V2[t1] = wakeup /\ V2[t2] = wakeup) => (t1 = t2)

\* Should be VIOLATED: every task can run to completion (needs wakeups).
NotAllDone == ~(\A t \in Tasks : V2[t] = done)

\* Should be VIOLATED: the deadlock is reachable.
NoDeadlock == ~(/\ V1 = locked
                /\ \A t \in Tasks : V2[t] \in {canceled, waiting}
                /\ \E t \in Tasks : V2[t] = waiting)
=============================================================================
