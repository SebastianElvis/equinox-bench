---------------------------------- MODULE Probe ----------------------------------
EXTENDS Solution

\* Both are expected to be VIOLATED (the situations are reachable).

\* one object purged and deleted, one purged while targeted, one aborted target
RA == ~(\E a, b, c \in Object : /\ a # b /\ b # c /\ a # c
                                /\ V2[a] = O11 /\ a \in V1
                                /\ V2[b] = O11 /\ b \in V3
                                /\ V2[c] = O8  /\ c \in V3)

\* every object deleted
RB == V1 # Object
=============================================================================
