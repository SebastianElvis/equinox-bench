------------------------------- MODULE Check -------------------------------
EXTENDS Solution, Naturals, Sequences, FiniteSets

HiddenVars == <<up, reachable, leader, log, replicas, executed,
                currentLease, leaseTarget, canCheckpoint, takingCheckpoint,
                timedOut, votePayload, checkpoint, faultsUsed>>

HPrefix(s, t) == Len(s) <= Len(t) /\ s = SubSeq(t, 1, Len(s))

HiddenSafety ==
    /\ TypeOK
    /\ \A n \in Node : HPrefix(replicas[n], log)
    /\ \A n \in Node : executed[n] <= Len(replicas[n])
    /\ Cardinality({n \in Node : canCheckpoint[n] \/ takingCheckpoint[n]}) <= 1
    /\ leader \in Node => ~canCheckpoint[leader] /\ ~takingCheckpoint[leader]
    /\ \A n \in Node :
          canCheckpoint[n] =>
            /\ up[n]
            /\ currentLease[n] \in 1..Len(log)
            /\ leaseTarget[n] = n
            /\ currentLease[n] \notin timedOut
    /\ \A n \in Node : takingCheckpoint[n] => up[n] /\ canCheckpoint[n]
    /\ checkpoint <= Len(log)

ReachLeader == leader \in Node
ReachLease == Len(log) >= 1 /\ \E n \in Node : currentLease[n] = 1
ReachLaggingReplica == \E n \in Node : Len(replicas[n]) < Len(log)
ReachPropagated == Len(log) >= 1 /\ \A n \in Node : replicas[n] = log
ReachPermission == \E n \in Node : canCheckpoint[n]
ReachTaking == \E n \in Node : takingCheckpoint[n]
ReachFinished == checkpoint >= 1 /\ \E n \in Node : votePayload[n] >= 2
ReachTimeout == timedOut # {}
ReachFailure == \E n \in Node : ~up[n]
ReachRecovered == faultsUsed > 0 /\ \A n \in Node : up[n]
ReachPartition == \E n \in Node : ~reachable[n]
ReachRepaired == faultsUsed > 0 /\ \A n \in Node : reachable[n]
ReachFailover == faultsUsed > 0 /\ leader \in Node
ReachSecondLease == Len(log) >= 2
ReachCheckpointRecovery ==
    checkpoint > 0 /\ \E n \in Node : up[n] /\ executed[n] = checkpoint

NotReachLeader == ~ReachLeader
NotReachLease == ~ReachLease
NotReachLaggingReplica == ~ReachLaggingReplica
NotReachPropagated == ~ReachPropagated
NotReachPermission == ~ReachPermission
NotReachTaking == ~ReachTaking
NotReachFinished == ~ReachFinished
NotReachTimeout == ~ReachTimeout
NotReachFailure == ~ReachFailure
NotReachRecovered == ~ReachRecovered
NotReachPartition == ~ReachPartition
NotReachRepaired == ~ReachRepaired
NotReachFailover == ~ReachFailover
NotReachSecondLease == ~ReachSecondLease
NotReachCheckpointRecovery == ~ReachCheckpointRecovery

CHExecute(n) == Execute(n)
CHStart(n) == StartCheckpoint(n)
CHFinish(n) == FinishCheckpoint(n)
CHPropagate(n) == \E s \in Node : Propagate(s, n)
CHElect == \E n \in Node : Elect(n)

FairSpec ==
    /\ Init /\ [][Next]_HiddenVars
    /\ \A n \in Node :
          /\ WF_HiddenVars(Recover(n)) /\ WF_HiddenVars(RestoreLink(n))
          /\ WF_HiddenVars(CHExecute(n)) /\ WF_HiddenVars(CHPropagate(n))
          /\ WF_HiddenVars(CHStart(n)) /\ WF_HiddenVars(CHFinish(n))
    /\ WF_HiddenVars(CHElect)

UnfairSpec == Init /\ [][Next]_HiddenVars

NoStartFairSpec ==
    /\ Init /\ [][Next]_HiddenVars
    /\ \A n \in Node :
          /\ WF_HiddenVars(Recover(n)) /\ WF_HiddenVars(RestoreLink(n))
          /\ WF_HiddenVars(CHExecute(n)) /\ WF_HiddenVars(CHPropagate(n))
          /\ WF_HiddenVars(CHFinish(n))
    /\ WF_HiddenVars(CHElect)

NoFinishFairSpec ==
    /\ Init /\ [][Next]_HiddenVars
    /\ \A n \in Node :
          /\ WF_HiddenVars(Recover(n)) /\ WF_HiddenVars(RestoreLink(n))
          /\ WF_HiddenVars(CHExecute(n)) /\ WF_HiddenVars(CHPropagate(n))
          /\ WF_HiddenVars(CHStart(n))
    /\ WF_HiddenVars(CHElect)

HiddenCheckpointProgress ==
    /\ \A n \in Node : [](takingCheckpoint[n] => <>~takingCheckpoint[n])
    /\ \A n \in Node :
          [](canCheckpoint[n] => <>(takingCheckpoint[n] \/ ~canCheckpoint[n]))

=============================================================================
