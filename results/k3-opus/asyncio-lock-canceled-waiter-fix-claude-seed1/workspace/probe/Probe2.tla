---------------------------------- MODULE Probe2 ----------------------------------
EXTENDS Solution

\* Expected to be VIOLATED: release must be able to skip a leading canceled
\* entry and wake a waiter that is not at the head of the sequence; the woken
\* task then removes its own (non-head) entry.
NoMidSequenceWakeUp ==
    [][ ~(\E t \in Tasks : /\ V2[t] = wakeup
                           /\ V2'[t] = acquired
                           /\ Len(V3) > 1
                           /\ V3[1] # t) ]_vars
==================================================================================
