---------------------------- MODULE Probe ----------------------------
EXTENDS Solution

NoFairSpec == Init /\ [][Next]_vars

\* purge is irreversible: purged only stays purged or becomes deleted
PurgeIrreversible == [][\A s \in Session : V1[s] = O15 => V1'[s] \in {O15, O12}]_vars

\* reachability probes (expected to be violated)
NotAllDeleted == ~(\A s \in Session : V1[s] = O12)
NoAbortThenClose == ~(\E s \in Session : V1[s] = O11) \/ ~(\E s \in Session : V1[s] = O14)
=======================================================================
