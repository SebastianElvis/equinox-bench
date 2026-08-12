---------------------------- MODULE Probe ----------------------------
EXTENDS Solution

NoHit == \A k \in Key : O1(k).kind = "miss"

NoTornDetected == \A a \in LeafSlots : ~(V2[a] # NONE /\ V2[a].kind = "leaf" /\ ~V2[a].ok)

=============================================================================
