------------------------------- MODULE Probe -------------------------------
EXTENDS Solution

\* Expected to FAIL: a targeted object may be untargeted before finalizing.
P1 == \A o \in Object : (o \in V2) ~> (V1[o] = O9)

\* Expected to FAIL: reachability probe, a targeted finalized object exists.
R1 == ~(\E o \in Object : V1[o] = O9 /\ o \in V2)

============================================================================
