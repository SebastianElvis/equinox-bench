------------------------------- MODULE Probe -------------------------------
EXTENDS Solution

\* Each of these should be VIOLATED, witnessing that the situation is reachable.
P1  == V5 = {}                                  \* deferred retirement happens
P2  == V9 = {}                                  \* failed-write reservation happens
P3  == V6 = {}                                  \* registering reader exists
P4  == V8 = {}                                  \* published reader exists
P5  == V4 = FALSE                               \* recovery state reachable
P6  == ~(V4 /\ O2 # {})                         \* recovery with a live root
P7  == ~(V5 # {} /\ V8 # {})                    \* pinned pending free
P8  == ~(\E r \in V8 : O9(r) # O2)              \* stale published view
P9  == ~(\E r \in V8 : \E l \in O9(r) : l \in V5)  \* pin protects a retired page
P10 == ~(V9 # {} /\ O2 # {})                    \* reservation beside committed data
P11 == V1 = 1                                   \* commits happen
P12 == ~(V4 /\ V3 # {})                         \* rebuilt bitmap marks pages in use
=============================================================================
