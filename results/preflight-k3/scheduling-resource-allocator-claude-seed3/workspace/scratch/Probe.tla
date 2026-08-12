------------------------------- MODULE Probe -------------------------------
EXTENDS Solution

\* Each of these should be VIOLATED (the situation is reachable).
P1 == ~(Len(V2) = 3)
P2 == ~(\E c \in Clients : V1[c] = Resources)
P3 == ~(\E i \in DOMAIN V2, j \in DOMAIN V2 : i < j /\ V1[V2[j]] # {})
P4 == ~(\E c \in Clients : V3[c] # {} /\ V1[c] # {})
P5 == ~(\E c \in Clients : c \notin O10(V2) /\ V1[c] # {} /\ V3[c] = {})
P6 == ~(Len(V2) = 2 /\ \E c \in Clients : c \notin O10(V2) /\ V3[c] = {} /\ V1[c] # {})
=============================================================================
