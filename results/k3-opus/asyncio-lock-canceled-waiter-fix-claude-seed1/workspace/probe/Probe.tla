---------------------------------- MODULE Probe ----------------------------------
EXTENDS Solution

\* Expected to be VIOLATED: some task must be able to go from running straight
\* to acquired while the waiter sequence still holds stale (canceled) entries.
\* That step is the fix.
NoFixedStaleAcquire ==
    [][ ~(\E t \in Tasks : /\ V2[t] = running
                           /\ V2'[t] = acquired
                           /\ V3 # <<>>
                           /\ AllWaitersCanceled) ]_vars
==================================================================================
