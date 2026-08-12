------------------------------- MODULE Probe -------------------------------
EXTENDS Solution

\* Each of these should be VIOLATED, witnessing that the behaviour is reachable.
P1 == \A k \in Key : O1(k).kind # "hit"                    \* a hit happens
P2 == ~(\E l \in LBA : V2[l] # NONE /\ ~V2[l].ok)          \* a torn page lands
P3 == ~(V5 # NONE /\ ~SomeValidMeta)                       \* A5 recovery used
P4 == ~(\E k \in Key : V1[k] # {} /\ O1(k).kind = "miss"
        /\ ~SomeValidMeta /\ V3 = {})                      \* committed data lost
P5 == ~(V5 # NONE /\ V2[V5] = NONE)                        \* root points nowhere
P6 == ~(\E m \in MetaSlots : IsValidMeta(m)
        /\ \E n \in MetaSlots \ {m} : IsValidMeta(n)
        /\ V2[m].txn # V2[n].txn)                          \* both metas valid, toggled
=============================================================================
