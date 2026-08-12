--------------------------------- MODULE Probe3 ---------------------------------
EXTENDS Solution

\* Deletion without the protection of targeted registered objects.
BadDelete(O) == /\ O # {}
                /\ \A o \in O : V2[o] \in {O12, O8, O11}
                /\ V1' = V1 \cup O
                /\ UNCHANGED <<V2, V3>>

BadNext == Next \/ \E O \in SUBSET Object : BadDelete(O)

BadSpec == Init /\ [][BadNext]_vars /\ O6
=============================================================================
