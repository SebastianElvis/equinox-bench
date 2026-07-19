-------------------------------- MODULE Check --------------------------------
EXTENDS Solution

Obs == <<up, term, role, votedFor, log, commitIndex, votes,
         nextIndex, matchIndex, elected, committed>>

HiddenElectionSafety ==
    \A a, b \in elected :
      a.term = b.term => a.leader = b.leader

HiddenCommitSafety ==
    \A a, b \in committed :
      a.index = b.index => a.entry = b.entry

HiddenCommittedPrefixes ==
    /\ \A s \in Server : commitIndex[s] <= Len(log[s])
    /\ \A r \in committed, s \in Server :
         commitIndex[s] >= r.index => log[s][r.index] = r.entry

HiddenSafety ==
    TypeOK /\ HiddenElectionSafety /\ HiddenCommitSafety /\
    HiddenCommittedPrefixes

HiddenQuorum(q) ==
    q \subseteq Server /\ 2 * Cardinality(q) > Cardinality(Server)

HiddenPending(l, q) ==
    /\ up[l]
    /\ role[l] = "leader"
    /\ commitIndex[l] < Len(log[l])
    /\ log[l][Len(log[l])].term = term[l]
    /\ HiddenQuorum(q)
    /\ \A s \in q : up[s]

HiddenResolved(l, q) ==
    \/ commitIndex[l] = Len(log[l])
    \/ ~up[l]
    \/ role[l] # "leader"
    \/ \E s \in q : ~up[s]

HiddenLiveness ==
    \A l \in Server, q \in SUBSET Server :
      HiddenPending(l, q) ~> HiddenResolved(l, q)

HiddenRequiredFairness ==
    /\ \A l, f \in Server : WF_Obs(Replicate(l, f))
    /\ \A l \in Server : WF_Obs(AdvanceCommit(l))

CandidateExists == \E s \in Server : role[s] = "candidate"
LeaderExists == \E s \in Server : role[s] = "leader"
DownExists == \E s \in Server : ~up[s]
LogExists == \E s \in Server : Len(log[s]) > 0
CommitExists == committed # {}

NoCandidate == ~CandidateExists
NoLeader == ~LeaderExists
NoDown == ~DownExists
NoLog == ~LogExists
NoCommit == ~CommitExists

UnfairSpec == Init /\ [][Next]_Obs

NoReplicationFairness ==
    \A l \in Server : WF_Obs(AdvanceCommit(l))

NoReplicationFairSpec ==
    Init /\ [][Next]_Obs /\ NoReplicationFairness

NoAdvanceFairness ==
    \A l, f \in Server : WF_Obs(Replicate(l, f))

NoAdvanceFairSpec ==
    Init /\ [][Next]_Obs /\ NoAdvanceFairness

=============================================================================
