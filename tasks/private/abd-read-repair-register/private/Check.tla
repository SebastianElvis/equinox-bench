------------------------------- MODULE Check -------------------------------
EXTENDS Solution

Obs == <<phase, operation, pendingValue, responses,
         responseSeq, responseValue, propSeq, propValue, writeAcks,
         replicaSeq, replicaValue, up, result, done, startSeq,
         lastCompletedSeq, lastCompletedValue>>

HiddenQuorum(Q) ==
    /\ Q \subseteq Replica
    /\ 2 * Cardinality(Q) > Cardinality(Replica)

HiddenPairConsistency ==
    /\ \A r \in Replica :
         (replicaSeq[r] = 0) = (replicaValue[r] = Bottom)
    /\ \A r, s \in Replica :
         /\ replicaSeq[r] = replicaSeq[s]
         /\ replicaSeq[r] # 0
         => replicaValue[r] = replicaValue[s]
    /\ (lastCompletedSeq = 0) = (lastCompletedValue = Bottom)

HiddenPhaseDiscipline ==
    \A c \in Client :
      /\ operation[c] = "none" => phase[c] = "idle"
      /\ phase[c] # "idle" => operation[c] # "none"
      /\ phase[c] = "query" => responses[c] \subseteq Replica
      /\ phase[c] = "propagate" =>
           /\ HiddenQuorum(responses[c])
           /\ propValue[c] # Bottom \/ propSeq[c] = 0
      /\ done[c] =>
           /\ phase[c] = "idle"
           /\ operation[c] # "none"
           /\ HiddenQuorum(writeAcks[c])
      /\ operation[c] = "write" => c = Writer

HiddenCompletion ==
    /\ \A c \in Client :
         /\ done[c] /\ operation[c] = "read" =>
              /\ result[c] = propValue[c]
              /\ propSeq[c] >= startSeq[c]
         /\ done[c] /\ operation[c] = "write" =>
              /\ lastCompletedSeq = propSeq[c]
              /\ lastCompletedValue = propValue[c]
    /\ lastCompletedSeq # 0 =>
         \E Q \in SUBSET Replica :
           /\ HiddenQuorum(Q)
           /\ \A r \in Q : replicaSeq[r] >= lastCompletedSeq

HiddenSafety ==
    /\ TypeOK
    /\ HiddenPairConsistency
    /\ HiddenPhaseDiscipline
    /\ HiddenCompletion

QueryExists == \E c \in Client : phase[c] = "query"
PropagateExists == \E c \in Client : phase[c] = "propagate"
DoneExists == \E c \in Client : done[c]
WriteDone == done[Writer] /\ operation[Writer] = "write"
ReadRepairExists ==
    \E c \in Client :
      /\ operation[c] = "read"
      /\ phase[c] = "propagate"
      /\ propSeq[c] > 0
      /\ writeAcks[c] # {}
StaleAckExists ==
    \E c \in Client :
      \E r \in writeAcks[c] :
        replicaSeq[r] > propSeq[c]

NoQuery == ~QueryExists
NoPropagate == ~PropagateExists
NoDone == ~DoneExists
NoWriteDone == ~WriteDone
NoReadRepair == ~ReadRepairExists
NoStaleAck == ~StaleAckExists
AllUp == up = Replica

HiddenFairness ==
    /\ \A c \in Client, r \in Replica : WF_Obs(QueryAck(c, r))
    /\ \A c \in Client : WF_Obs(Select(c))
    /\ \A c \in Client, r \in Replica : WF_Obs(PropagateAck(c, r))
    /\ \A c \in Client : WF_Obs(Finish(c))

HiddenProgress ==
    \A c \in Client, Q \in SUBSET Replica :
      [](/\ phase[c] # "idle"
         /\ <>[](/\ HiddenQuorum(Q) /\ Q \subseteq up)
         => <>done[c])

HiddenCandidateProgress == HiddenProgress
HiddenRequiredFairness == HiddenFairness

FairSpec == Init /\ [][Next]_Obs /\ HiddenFairness
UnfairSpec == Init /\ [][Next]_Obs

NoQueryFairness ==
    /\ \A c \in Client : WF_Obs(Select(c))
    /\ \A c \in Client, r \in Replica : WF_Obs(PropagateAck(c, r))
    /\ \A c \in Client : WF_Obs(Finish(c))
NoQueryFairSpec == Init /\ [][Next]_Obs /\ NoQueryFairness

NoPropagateFairness ==
    /\ \A c \in Client, r \in Replica : WF_Obs(QueryAck(c, r))
    /\ \A c \in Client : WF_Obs(Select(c))
    /\ \A c \in Client : WF_Obs(Finish(c))
NoPropagateFairSpec == Init /\ [][Next]_Obs /\ NoPropagateFairness

=============================================================================
