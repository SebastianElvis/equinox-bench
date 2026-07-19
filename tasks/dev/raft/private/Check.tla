-------------------------------- MODULE Check --------------------------------
EXTENDS Solution

Obs == <<proposed, up, currentTerm, votedFor, role, log,
         electionReq, voteResp, appendReq, appendResp,
         commitIndex, committed, elections, commitEvents, applied>>

HTerm == 0..MaxTerm
HEntry == [term : HTerm, cmd : Command]
HVoteReq == [cand : Server, term : HTerm, lastIndex : 0..MaxSlot, lastTerm : HTerm]
HVote == [voter : Server, cand : Server, term : HTerm]
HAppend ==
    [leader : Server, follower : Server, term : HTerm,
     prevIndex : 0..MaxSlot, prevTerm : HTerm, index : 1..MaxSlot,
     entryTerm : HTerm, cmd : Command, leaderCommit : 0..MaxSlot]
HAck ==
    [follower : Server, leader : Server, term : HTerm, index : 1..MaxSlot,
     leaderCommit : 0..MaxSlot, success : BOOLEAN]
HCommitted == [index : 1..MaxSlot, term : HTerm, cmd : Command]
HElection == [leader : Server, term : HTerm, log : Seq(HEntry)]
HCommit == [leader : Server, term : HTerm, index : 1..MaxSlot, log : Seq(HEntry)]

HMin(x, y) == IF x <= y THEN x ELSE y

HiddenTypes ==
    /\ Server # {} /\ Command # {}
    /\ MaxTerm \in Nat \ {0} /\ MaxSlot \in Nat \ {0}
    /\ None \notin Server
    /\ Cardinality({Follower, Candidate, Leader}) = 3
    /\ Quorum # {}
    /\ \A Q \in Quorum : Q \subseteq Server
    /\ \A Q, R \in Quorum : Q \cap R # {}
    /\ proposed \subseteq Command
    /\ up \subseteq Server
    /\ currentTerm \in [Server -> HTerm]
    /\ votedFor \in [Server -> Server \cup {None}]
    /\ role \in [Server -> {Follower, Candidate, Leader}]
    /\ log \in [Server -> Seq(HEntry)]
    /\ \A n \in Server : Len(log[n]) <= MaxSlot
    /\ electionReq \subseteq HVoteReq
    /\ voteResp \subseteq HVote
    /\ appendReq \subseteq HAppend
    /\ appendResp \subseteq HAck
    /\ commitIndex \in [Server -> 0..MaxSlot]
    /\ \A n \in Server : commitIndex[n] <= Len(log[n])
    /\ committed \subseteq HCommitted
    /\ elections \subseteq HElection
    /\ commitEvents \subseteq HCommit
    /\ applied \in [Server -> Seq(Command)]
    /\ \A n \in Server : Len(applied[n]) <= commitIndex[n]

HiddenElectionSafety ==
    \A t \in HTerm :
      Cardinality({e \in elections : e.term = t}) <= 1

HiddenLogMatching ==
    \A a, b \in Server :
      \A i \in 1..HMin(Len(log[a]), Len(log[b])) :
        log[a][i].term = log[b][i].term =>
          SubSeq(log[a], 1, i) = SubSeq(log[b], 1, i)

HiddenLeaderCompleteness ==
    \A r \in committed, e \in elections :
      e.term > r.term =>
        /\ Len(e.log) >= r.index
        /\ e.log[r.index] = [term |-> r.term, cmd |-> r.cmd]

HiddenCurrentTermCommit ==
    /\ \A x \in commitEvents :
         /\ Len(x.log) >= x.index
         /\ x.log[x.index].term = x.term
         /\ \A j \in 1..x.index :
              [index |-> j, term |-> x.log[j].term,
               cmd |-> x.log[j].cmd] \in committed
    /\ \A r, s \in committed : r.index = s.index => r = s

HiddenCommitQuorum ==
    \A x \in commitEvents :
      \E Q \in Quorum :
        Q \subseteq
          ({x.leader} \cup
            {n \in Server :
               \E a \in appendResp :
                 /\ a.follower = n
                 /\ a.leader = x.leader
                 /\ a.term = x.term
                 /\ a.success
                 /\ a.index >= x.index})

HiddenAckSoundness ==
    \A a \in appendResp :
      a.success =>
        \E m \in appendReq :
          /\ m.follower = a.follower /\ m.leader = a.leader
          /\ m.term = a.term /\ m.index = a.index
          /\ m.leaderCommit = a.leaderCommit

HiddenAppliedSafety ==
    \A n \in Server :
      \A i \in 1..Len(applied[n]) :
        \E r \in committed : r.index = i /\ r.cmd = applied[n][i]

HiddenSafety ==
    /\ HiddenTypes
    /\ HiddenElectionSafety
    /\ HiddenLogMatching
    /\ HiddenLeaderCompleteness
    /\ HiddenCurrentTermCommit
    /\ HiddenCommitQuorum
    /\ HiddenAckSoundness
    /\ HiddenAppliedSafety

HiddenLiveness ==
    \A n \in Server, i \in 1..MaxSlot :
      (n \in up /\ commitIndex[n] >= i) ~>
        (n \notin up \/ Len(applied[n]) >= i)

HiddenRequiredFairness ==
    /\ \A c \in Command : WF_Obs(Propose(c))
    /\ \A n \in Server : WF_Obs(StartElection(n)) /\ WF_Obs(Apply(n))
    /\ \A v, c \in Server, t \in HTerm : WF_Obs(GrantVote(v, c, t))
    /\ \A c \in Server, t \in HTerm : WF_Obs(BecomeLeader(c, t))
    /\ \A l \in Server, c \in Command : WF_Obs(AppendLocal(l, c))
    /\ \A l, f \in Server, i \in 1..MaxSlot : WF_Obs(SendAppend(l, f, i))
    /\ \A f, l \in Server, t \in HTerm, i \in 1..MaxSlot :
         WF_Obs(HandleAppend(f, l, t, i))
    /\ \A l \in Server, i \in 1..MaxSlot : WF_Obs(Commit(l, i))

NoFairSpec == Init /\ [][Next]_Obs

NoElectionFairness ==
    /\ \A c \in Command : WF_Obs(Propose(c))
    /\ \A n \in Server : WF_Obs(Apply(n))
    /\ \A v, c \in Server, t \in HTerm : WF_Obs(GrantVote(v, c, t))
    /\ \A c \in Server, t \in HTerm : WF_Obs(BecomeLeader(c, t))
    /\ \A l \in Server, c \in Command : WF_Obs(AppendLocal(l, c))
    /\ \A l, f \in Server, i \in 1..MaxSlot : WF_Obs(SendAppend(l, f, i))
    /\ \A f, l \in Server, t \in HTerm, i \in 1..MaxSlot :
         WF_Obs(HandleAppend(f, l, t, i))
    /\ \A l \in Server, i \in 1..MaxSlot : WF_Obs(Commit(l, i))
NoElectionFairSpec == Init /\ [][Next]_Obs /\ NoElectionFairness

NoApplyFairness ==
    /\ \A c \in Command : WF_Obs(Propose(c))
    /\ \A n \in Server : WF_Obs(StartElection(n))
    /\ \A v, c \in Server, t \in HTerm : WF_Obs(GrantVote(v, c, t))
    /\ \A c \in Server, t \in HTerm : WF_Obs(BecomeLeader(c, t))
    /\ \A l \in Server, c \in Command : WF_Obs(AppendLocal(l, c))
    /\ \A l, f \in Server, i \in 1..MaxSlot : WF_Obs(SendAppend(l, f, i))
    /\ \A f, l \in Server, t \in HTerm, i \in 1..MaxSlot :
         WF_Obs(HandleAppend(f, l, t, i))
    /\ \A l \in Server, i \in 1..MaxSlot : WF_Obs(Commit(l, i))
NoApplyFairSpec == Init /\ [][Next]_Obs /\ NoApplyFairness

NoHandleFairness ==
    /\ \A c \in Command : WF_Obs(Propose(c))
    /\ \A n \in Server : WF_Obs(StartElection(n)) /\ WF_Obs(Apply(n))
    /\ \A v, c \in Server, t \in HTerm : WF_Obs(GrantVote(v, c, t))
    /\ \A c \in Server, t \in HTerm : WF_Obs(BecomeLeader(c, t))
    /\ \A l \in Server, c \in Command : WF_Obs(AppendLocal(l, c))
    /\ \A l, f \in Server, i \in 1..MaxSlot : WF_Obs(SendAppend(l, f, i))
    /\ \A l \in Server, i \in 1..MaxSlot : WF_Obs(Commit(l, i))
NoHandleFairSpec == Init /\ [][Next]_Obs /\ NoHandleFairness

NoCommitFairness ==
    /\ \A c \in Command : WF_Obs(Propose(c))
    /\ \A n \in Server : WF_Obs(StartElection(n)) /\ WF_Obs(Apply(n))
    /\ \A v, c \in Server, t \in HTerm : WF_Obs(GrantVote(v, c, t))
    /\ \A c \in Server, t \in HTerm : WF_Obs(BecomeLeader(c, t))
    /\ \A l \in Server, c \in Command : WF_Obs(AppendLocal(l, c))
    /\ \A l, f \in Server, i \in 1..MaxSlot : WF_Obs(SendAppend(l, f, i))
    /\ \A f, l \in Server, t \in HTerm, i \in 1..MaxSlot :
         WF_Obs(HandleAppend(f, l, t, i))
NoCommitFairSpec == Init /\ [][Next]_Obs /\ NoCommitFairness

NoProposed == proposed = {}
NoCrash == up = Server
NoRecovery == up = Server \/ up = {}
NoElectionReq == electionReq = {}
NoVotes == voteResp = {}
NoLeader == elections = {}
NoLog == \A n \in Server : log[n] = <<>>
NoAppendReq == appendReq = {}
NoAppendResp == appendResp = {}
NoCommit == committed = {}
NoApply == \A n \in Server : applied[n] = <<>>

HiddenMediumBound ==
    /\ Cardinality(electionReq) <= 2
    /\ Cardinality(voteResp) <= 4
    /\ Cardinality(appendReq) <= 3
    /\ Cardinality(appendResp) <= 3
    /\ Cardinality(elections) <= 2
    /\ Cardinality(commitEvents) <= 2

EdgeLeader == elections # {}
EdgeCommitted == \E r \in committed : r.index = MaxSlot
EdgeApplied == Len(applied[CHOOSE n \in Server : TRUE]) = MaxSlot
AllUp == up = Server
TermBoundReached == \E n \in Server : currentTerm[n] = MaxTerm
ElectionProgress == AllUp ~> (EdgeLeader \/ ~AllUp \/ TermBoundReached)
EdgeReadyToApply ==
    LET n == CHOOSE s \in Server : TRUE
    IN n \in up /\ commitIndex[n] = MaxSlot
ApplyProgress == EdgeReadyToApply ~> (EdgeApplied \/ ~AllUp)

Responded(m) ==
    \E a \in appendResp :
      a.follower = m.follower /\ a.leader = m.leader /\
      a.term = m.term /\ a.index = m.index /\
      a.leaderCommit = m.leaderCommit
PendingAppend(f, l, t, i, k) ==
    \E m \in appendReq :
      m.follower = f /\ m.leader = l /\ m.term = t /\
      m.index = i /\ m.leaderCommit = k
RespondedAppend(f, l, t, i, k) ==
    \E a \in appendResp :
      a.follower = f /\ a.leader = l /\ a.term = t /\
      a.index = i /\ a.leaderCommit = k
DeliveryProgress ==
    \A f, l \in Server, t \in HTerm,
       i \in 1..MaxSlot, k \in 0..MaxSlot :
      (PendingAppend(f, l, t, i, k) /\ f \in up) ~>
        (f \notin up \/ RespondedAppend(f, l, t, i, k))

HFollowers(l, t, i) ==
    {n \in Server :
       \E a \in appendResp :
         a.follower = n /\ a.leader = l /\ a.term = t /\
         a.success /\ a.index >= i}
HReady(l, i) ==
    /\ l \in up /\ role[l] = Leader
    /\ i \in (commitIndex[l] + 1)..Len(log[l])
    /\ log[l][i].term = currentTerm[l]
    /\ \E Q \in Quorum : Q \subseteq ({l} \cup HFollowers(l, currentTerm[l], i))
HCommittedAt(i) == \E r \in committed : r.index = i
CommitProgress ==
    \A l \in Server, i \in 1..MaxSlot :
      HReady(l, i) ~>
        (HCommittedAt(i) \/ l \notin up \/ role[l] # Leader)

=============================================================================
