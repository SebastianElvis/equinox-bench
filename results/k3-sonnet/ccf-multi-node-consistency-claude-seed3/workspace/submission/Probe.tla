---------------------------- MODULE Probe ----------------------------
EXTENDS Solution

NeverCommitted == \A i \in 1..Len(V1) : ~(V1[i].type = TxStatusReceived /\ V1[i].status = CommittedStatus)
NeverInvalid == \A i \in 1..Len(V1) : ~(V1[i].type = TxStatusReceived /\ V1[i].status = InvalidStatus)
NeverThreeBranches == Len(V2) < ViewLimit
NeverExecuted == ExecutedIds = {}
============================================================================
