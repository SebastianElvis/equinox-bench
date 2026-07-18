------------------------------- MODULE Check -------------------------------
EXTENDS Solution, Naturals, FiniteSets

HiddenVars == <<up, faultsUsed, term, role, log, members, configVersion,
                configTerm, committed>>

HQuorums(S) == {Q \in SUBSET S : Cardinality(Q) * 2 > Cardinality(S)}
HPrefix(a, b) == Len(a) <= Len(b) /\ a = SubSeq(b, 1, Len(a))
HContains(n, c) ==
    Len(log[n]) >= c.index
    /\ log[n][c.index] = [term |-> c.term, value |-> c.value]

HiddenSafety ==
    /\ TypeOK
    /\ \A a, b \in up :
         role[a] = "leader" /\ role[b] = "leader" /\ term[a] = term[b] => a = b
    /\ \A a, b \in committed : a.index = b.index => a = b
    /\ \A n \in up :
         role[n] = "leader" =>
           \A c \in committed : c.term <= term[n] => HContains(n, c)
    /\ \A n \in Node :
         members[n] # {}

ReachLeader == \E n \in up : role[n] = "leader"
ReachAppend == \E n \in Node : Len(log[n]) > 0
ReachReplica ==
    \E a, b \in Node : a # b /\ Len(log[a]) > 0 /\ log[a] = log[b]
ReachCommit == committed # {}
ReachReconfiguration ==
    \E n \in Node :
      configVersion[n] > 1 /\ members[n] # InitialMembers
ReachConfigInstall ==
    \E a, b \in Node :
      a # b /\ configVersion[a] > 1 /\ configVersion[b] = configVersion[a]
ReachCrash == up # Node
ReachRecovery == faultsUsed > 0 /\ up = Node
ReachTermObservation ==
    \E a, b \in Node : a # b /\ term[a] = term[b] /\ term[a] > 0
ReachDivergence ==
    \E a, b \in Node :
      Len(log[a]) > 0 /\ Len(log[b]) > 0 /\ ~HPrefix(log[a], log[b])
ReachRollback ==
    \E a, b \in Node :
      a # b /\ Len(log[a]) = 0 /\ Len(log[b]) > 0 /\ term[a] = term[b]
ReachFailoverCommit ==
    \E c \in committed, n \in up :
      role[n] = "leader" /\ term[n] > c.term /\ HContains(n, c)

NotReachLeader == ~ReachLeader
NotReachAppend == ~ReachAppend
NotReachReplica == ~ReachReplica
NotReachCommit == ~ReachCommit
NotReachReconfiguration == ~ReachReconfiguration
NotReachConfigInstall == ~ReachConfigInstall
NotReachCrash == ~ReachCrash
NotReachRecovery == ~ReachRecovery
NotReachTermObservation == ~ReachTermObservation
NotReachDivergence == ~ReachDivergence
NotReachRollback == ~ReachRollback
NotReachFailoverCommit == ~ReachFailoverCommit

HCommit(n) == \E Q \in SUBSET Node : Commit(n, Q)

HiddenRequiredFairness ==
    /\ \A a, b \in Node :
         /\ WF_HiddenVars(Replicate(a, b))
         /\ WF_HiddenVars(Rollback(a, b))
         /\ WF_HiddenVars(InstallConfig(a, b))
         /\ WF_HiddenVars(ObserveTerm(a, b))
    /\ \A n \in Node : WF_HiddenVars(HCommit(n))

FairNext ==
    \/ \E a, b \in Node : Replicate(a, b)
    \/ \E a, b \in Node : Rollback(a, b)
    \/ \E a, b \in Node : InstallConfig(a, b)
    \/ \E a, b \in Node : ObserveTerm(a, b)
    \/ \E n \in Node, Q \in SUBSET Node : Commit(n, Q)

FairSpec ==
    /\ Init
    /\ [][Next]_HiddenVars
    /\ HiddenRequiredFairness

NoCommitFairness ==
    /\ Init
    /\ [][Next]_HiddenVars
    /\ \A a, b \in Node :
         /\ WF_HiddenVars(Replicate(a, b))
         /\ WF_HiddenVars(Rollback(a, b))
         /\ WF_HiddenVars(InstallConfig(a, b))
         /\ WF_HiddenVars(ObserveTerm(a, b))

NoReplicateFairness ==
    /\ Init
    /\ [][Next]_HiddenVars
    /\ \A a, b \in Node :
         /\ WF_HiddenVars(Rollback(a, b))
         /\ WF_HiddenVars(InstallConfig(a, b))
         /\ WF_HiddenVars(ObserveTerm(a, b))
    /\ \A n \in Node : WF_HiddenVars(HCommit(n))

UnfairSpec == Init /\ [][Next]_HiddenVars

HiddenCommitReady(n) == ENABLED HCommit(n)
HiddenCommittedLast(n) ==
    Len(log[n]) > 0
    /\ [index |-> Len(log[n]),
        term |-> log[n][Len(log[n])].term,
        value |-> log[n][Len(log[n])].value] \in committed

HiddenCommitProgress ==
    \A n \in Node :
      HiddenCommitReady(n) ~> (~HiddenCommitReady(n) \/ HiddenCommittedLast(n))

HiddenReplicationProgress ==
    \A a, b \in Node :
      ENABLED Replicate(a, b) ~> ~ENABLED Replicate(a, b)

HiddenRollbackProgress ==
    \A a, b \in Node :
      ENABLED Rollback(a, b) ~> ~ENABLED Rollback(a, b)

HiddenConfigProgress ==
    \A a, b \in Node :
      ENABLED InstallConfig(a, b) ~> ~ENABLED InstallConfig(a, b)

HiddenTermProgress ==
    \A a, b \in Node :
      ENABLED ObserveTerm(a, b) ~> ~ENABLED ObserveTerm(a, b)

HiddenProgress ==
    /\ HiddenCommitProgress
    /\ HiddenReplicationProgress
    /\ HiddenRollbackProgress
    /\ HiddenConfigProgress
    /\ HiddenTermProgress

=============================================================================
