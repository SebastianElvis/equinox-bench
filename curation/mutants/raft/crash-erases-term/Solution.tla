------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, Sequences, TLC

CONSTANTS Server, Command, Quorum, MaxTerm, MaxSlot,
          Follower, Candidate, Leader, None

Term == 0..MaxTerm
LogEntry == [term : Term, cmd : Command]
RequestVoteRecord ==
    [cand : Server, term : Term, lastIndex : 0..MaxSlot, lastTerm : Term]
VoteRecord == [voter : Server, cand : Server, term : Term]
AppendRecord ==
    [leader : Server, follower : Server, term : Term,
     prevIndex : 0..MaxSlot, prevTerm : Term,
     index : 1..MaxSlot, entryTerm : Term, cmd : Command,
     leaderCommit : 0..MaxSlot]
AckRecord ==
    [follower : Server, leader : Server, term : Term,
     index : 1..MaxSlot, leaderCommit : 0..MaxSlot, success : BOOLEAN]
CommittedRecord == [index : 1..MaxSlot, term : Term, cmd : Command]
ElectionHistoryRecord == [leader : Server, term : Term, log : Seq(LogEntry)]
CommitHistoryRecord ==
    [leader : Server, term : Term, index : 1..MaxSlot, log : Seq(LogEntry)]

VARIABLES proposed, up, currentTerm, votedFor, role, log,
          electionReq, voteResp, appendReq, appendResp,
          commitIndex, committed, elections, commitEvents, applied

vars == <<proposed, up, currentTerm, votedFor, role, log,
          electionReq, voteResp, appendReq, appendResp,
          commitIndex, committed, elections, commitEvents, applied>>

QuorumAssumption ==
    /\ Quorum # {}
    /\ \A Q \in Quorum : Q \subseteq Server
    /\ \A Q, R \in Quorum : Q \cap R # {}

Assumptions ==
    /\ Server # {}
    /\ Command # {}
    /\ MaxTerm \in Nat \ {0}
    /\ MaxSlot \in Nat \ {0}
    /\ None \notin Server
    /\ Cardinality({Follower, Candidate, Leader}) = 3
    /\ QuorumAssumption

TypeOK ==
    /\ Assumptions
    /\ proposed \subseteq Command
    /\ up \subseteq Server
    /\ currentTerm \in [Server -> Term]
    /\ votedFor \in [Server -> Server \cup {None}]
    /\ role \in [Server -> {Follower, Candidate, Leader}]
    /\ log \in [Server -> Seq(LogEntry)]
    /\ \A n \in Server : Len(log[n]) <= MaxSlot
    /\ electionReq \subseteq RequestVoteRecord
    /\ voteResp \subseteq VoteRecord
    /\ appendReq \subseteq AppendRecord
    /\ appendResp \subseteq AckRecord
    /\ commitIndex \in [Server -> 0..MaxSlot]
    /\ \A n \in Server : commitIndex[n] <= Len(log[n])
    /\ committed \subseteq CommittedRecord
    /\ elections \subseteq ElectionHistoryRecord
    /\ commitEvents \subseteq CommitHistoryRecord
    /\ applied \in [Server -> Seq(Command)]
    /\ \A n \in Server : Len(applied[n]) <= commitIndex[n]

Init ==
    /\ proposed = {}
    /\ up = Server
    /\ currentTerm = [n \in Server |-> 0]
    /\ votedFor = [n \in Server |-> None]
    /\ role = [n \in Server |-> Follower]
    /\ log = [n \in Server |-> <<>>]
    /\ electionReq = {}
    /\ voteResp = {}
    /\ appendReq = {}
    /\ appendResp = {}
    /\ commitIndex = [n \in Server |-> 0]
    /\ committed = {}
    /\ elections = {}
    /\ commitEvents = {}
    /\ applied = [n \in Server |-> <<>>]

LastTerm(s) == IF Len(s) = 0 THEN 0 ELSE s[Len(s)].term
Min2(x, y) == IF x <= y THEN x ELSE y
Max2(x, y) == IF x >= y THEN x ELSE y
EntryAt(s, i) == [term |-> s[i].term, cmd |-> s[i].cmd]

UpToDate(q, n) ==
    \/ q.lastTerm > LastTerm(log[n])
    \/ q.lastTerm = LastTerm(log[n]) /\ q.lastIndex >= Len(log[n])

ElectionVotes(c, t) ==
    {n \in Server :
       [voter |-> n, cand |-> c, term |-> t] \in voteResp}

SuccessfulFollowers(l, t, i) ==
    {n \in Server :
       \E a \in appendResp :
         a.follower = n /\ a.leader = l /\ a.term = t /\
         a.success /\ a.index >= i /\ a.index <= Len(log[l]) /\
         \E m \in appendReq :
           /\ m.follower = a.follower /\ m.leader = a.leader
           /\ m.term = a.term /\ m.index = a.index
           /\ m.leaderCommit = a.leaderCommit
           /\ m.entryTerm = log[l][a.index].term
           /\ m.cmd = log[l][a.index].cmd}

ReplicatedByQuorum(l, t, i) ==
    \E Q \in Quorum : Q \subseteq ({l} \cup SuccessfulFollowers(l, t, i))

PrefixMatches(m, f) ==
    /\ m.prevIndex <= Len(log[f])
    /\ (m.prevIndex = 0 \/ log[f][m.prevIndex].term = m.prevTerm)

LogAfter(m, f) ==
    IF m.index <= Len(log[f]) /\
       log[f][m.index] = [term |-> m.entryTerm, cmd |-> m.cmd]
    THEN log[f]
    ELSE Append(SubSeq(log[f], 1, m.index - 1),
                [term |-> m.entryTerm, cmd |-> m.cmd])

ChosenAt(i, t, c) ==
    [index |-> i, term |-> t, cmd |-> c] \in committed

Propose(c) ==
    /\ c \in Command
    /\ c \notin proposed
    /\ proposed' = proposed \cup {c}
    /\ UNCHANGED <<up, currentTerm, votedFor, role, log,
                   electionReq, voteResp, appendReq, appendResp,
                   commitIndex, committed, elections, commitEvents, applied>>

Crash(n) ==
    /\ n \in up
    /\ up' = up \ {n}
    /\ role' = [role EXCEPT ![n] = Follower]
    /\ commitIndex' = [commitIndex EXCEPT ![n] = 0]
    /\ applied' = [applied EXCEPT ![n] = <<>>]
    /\ currentTerm' = [currentTerm EXCEPT ![n] = 0]
    /\ UNCHANGED <<proposed, votedFor, log,
                   electionReq, voteResp, appendReq, appendResp,
                   committed, elections, commitEvents>>

Recover(n) ==
    /\ n \in Server \ up
    /\ up' = up \cup {n}
    /\ role' = [role EXCEPT ![n] = Follower]
    /\ UNCHANGED <<proposed, currentTerm, votedFor, log,
                   electionReq, voteResp, appendReq, appendResp,
                   commitIndex, committed, elections, commitEvents, applied>>

StartElection(n) ==
    /\ n \in up
    /\ role[n] # Leader
    /\ currentTerm[n] < MaxTerm
    /\ LET t == currentTerm[n] + 1
       IN /\ currentTerm' = [currentTerm EXCEPT ![n] = t]
          /\ votedFor' = [votedFor EXCEPT ![n] = n]
          /\ role' = [role EXCEPT ![n] = Candidate]
          /\ electionReq' =
               electionReq \cup
                 {[cand |-> n, term |-> t, lastIndex |-> Len(log[n]),
                   lastTerm |-> LastTerm(log[n])]}
          /\ voteResp' =
               voteResp \cup {[voter |-> n, cand |-> n, term |-> t]}
    /\ UNCHANGED <<proposed, up, log, appendReq, appendResp,
                   commitIndex, committed, elections, commitEvents, applied>>

GrantVote(v, c, t) ==
    /\ v \in up
    /\ c \in Server
    /\ v # c
    /\ t \in Term
    /\ \E q \in electionReq :
         /\ q.cand = c /\ q.term = t
         /\ t >= currentTerm[v]
         /\ (t > currentTerm[v] \/ votedFor[v] \in {None, c})
         /\ UpToDate(q, v)
         /\ currentTerm' = [currentTerm EXCEPT ![v] = t]
         /\ votedFor' = [votedFor EXCEPT ![v] = c]
         /\ role' = [role EXCEPT ![v] = Follower]
         /\ voteResp' =
              voteResp \cup {[voter |-> v, cand |-> c, term |-> t]}
    /\ UNCHANGED <<proposed, up, log, electionReq, appendReq, appendResp,
                   commitIndex, committed, elections, commitEvents, applied>>

BecomeLeader(c, t) ==
    /\ c \in up
    /\ t = currentTerm[c]
    /\ role[c] = Candidate
    /\ \E Q \in Quorum : Q \subseteq ElectionVotes(c, t)
    /\ role' = [role EXCEPT ![c] = Leader]
    /\ elections' =
         elections \cup {[leader |-> c, term |-> t, log |-> log[c]]}
    /\ UNCHANGED <<proposed, up, currentTerm, votedFor, log,
                   electionReq, voteResp, appendReq, appendResp,
                   commitIndex, committed, commitEvents, applied>>

AppendLocal(l, c) ==
    /\ l \in up
    /\ role[l] = Leader
    /\ c \in proposed
    /\ ~ \E i \in 1..Len(log[l]) : log[l][i].cmd = c
    /\ Len(log[l]) < MaxSlot
    /\ log' =
         [log EXCEPT ![l] =
           Append(@, [term |-> currentTerm[l], cmd |-> c])]
    /\ UNCHANGED <<proposed, up, currentTerm, votedFor, role,
                   electionReq, voteResp, appendReq, appendResp,
                   commitIndex, committed, elections, commitEvents, applied>>

SendAppend(l, f, i) ==
    /\ l \in up
    /\ f \in Server \ {l}
    /\ role[l] = Leader
    /\ i \in 1..Len(log[l])
    /\ LET p == i - 1
           pt == IF p = 0 THEN 0 ELSE log[l][p].term
           m == [leader |-> l, follower |-> f, term |-> currentTerm[l],
                 prevIndex |-> p, prevTerm |-> pt, index |-> i,
                 entryTerm |-> log[l][i].term, cmd |-> log[l][i].cmd,
                 leaderCommit |-> commitIndex[l]]
       IN /\ m \notin appendReq
          /\ appendReq' = appendReq \cup {m}
    /\ UNCHANGED <<proposed, up, currentTerm, votedFor, role, log,
                   electionReq, voteResp, appendResp, commitIndex,
                   committed, elections, commitEvents, applied>>

HandleAppend(f, l, t, i) ==
    /\ f \in up
    /\ l \in Server
    /\ t \in Term
    /\ i \in 1..MaxSlot
    /\ \E m \in appendReq :
         /\ m.follower = f /\ m.leader = l /\ m.term = t /\ m.index = i
         /\ ~ \E a \in appendResp :
              a.follower = f /\ a.leader = l /\ a.term = t /\
              a.index = i /\ a.leaderCommit = m.leaderCommit
         /\ IF t < currentTerm[f]
            THEN
              /\ appendResp' =
                   appendResp \cup
                     {[follower |-> f, leader |-> l, term |-> t,
                       index |-> i, leaderCommit |-> m.leaderCommit,
                       success |-> FALSE]}
              /\ UNCHANGED <<currentTerm, votedFor, role, log, commitIndex>>
            ELSE
              /\ currentTerm' = [currentTerm EXCEPT ![f] = t]
              /\ votedFor' =
                   [votedFor EXCEPT
                     ![f] = IF t > currentTerm[f] THEN None ELSE @]
              /\ role' = [role EXCEPT ![f] = Follower]
              /\ IF PrefixMatches(m, f)
                 THEN
                   LET nl == LogAfter(m, f)
                   IN /\ log' = [log EXCEPT ![f] = nl]
                      /\ commitIndex' =
                           [commitIndex EXCEPT
                             ![f] = Max2(@, Min2(m.leaderCommit, Len(nl)))]
                      /\ appendResp' =
                           appendResp \cup
                             {[follower |-> f, leader |-> l, term |-> t,
                               index |-> i, leaderCommit |-> m.leaderCommit,
                               success |-> TRUE]}
                 ELSE
                   /\ appendResp' =
                        appendResp \cup
                          {[follower |-> f, leader |-> l, term |-> t,
                            index |-> i, leaderCommit |-> m.leaderCommit,
                            success |-> FALSE]}
                   /\ UNCHANGED <<log, commitIndex>>
    /\ UNCHANGED <<proposed, up, electionReq, voteResp, appendReq,
                   committed, elections, commitEvents, applied>>

Commit(l, i) ==
    /\ l \in up
    /\ role[l] = Leader
    /\ i \in (commitIndex[l] + 1)..Len(log[l])
    /\ log[l][i].term = currentTerm[l]
    /\ ReplicatedByQuorum(l, currentTerm[l], i)
    /\ commitIndex' = [commitIndex EXCEPT ![l] = i]
    /\ committed' =
         committed \cup
           {[index |-> j, term |-> log[l][j].term, cmd |-> log[l][j].cmd]
              : j \in 1..i}
    /\ commitEvents' =
         commitEvents \cup
           {[leader |-> l, term |-> currentTerm[l],
             index |-> i, log |-> log[l]]}
    /\ UNCHANGED <<proposed, up, currentTerm, votedFor, role, log,
                   electionReq, voteResp, appendReq, appendResp,
                   elections, applied>>

Apply(n) ==
    /\ n \in up
    /\ Len(applied[n]) < commitIndex[n]
    /\ LET i == Len(applied[n]) + 1
       IN /\ [index |-> i, term |-> log[n][i].term,
               cmd |-> log[n][i].cmd] \in committed
          /\ applied' = [applied EXCEPT ![n] = Append(@, log[n][i].cmd)]
    /\ UNCHANGED <<proposed, up, currentTerm, votedFor, role, log,
                   electionReq, voteResp, appendReq, appendResp,
                   commitIndex, committed, elections, commitEvents>>

Next ==
    \/ \E c \in Command : Propose(c)
    \/ \E n \in Server : Crash(n) \/ Recover(n) \/ StartElection(n) \/ Apply(n)
    \/ \E v, c \in Server, t \in Term : GrantVote(v, c, t)
    \/ \E c \in Server, t \in Term : BecomeLeader(c, t)
    \/ \E l \in Server, c \in Command : AppendLocal(l, c)
    \/ \E l, f \in Server, i \in 1..MaxSlot : SendAppend(l, f, i)
    \/ \E f, l \in Server, t \in Term, i \in 1..MaxSlot :
         HandleAppend(f, l, t, i)
    \/ \E l \in Server, i \in 1..MaxSlot : Commit(l, i)
    \/ UNCHANGED vars

Fairness ==
    /\ \A c \in Command : WF_vars(Propose(c))
    /\ \A n \in Server : WF_vars(StartElection(n)) /\ WF_vars(Apply(n))
    /\ \A v, c \in Server, t \in Term : WF_vars(GrantVote(v, c, t))
    /\ \A c \in Server, t \in Term : WF_vars(BecomeLeader(c, t))
    /\ \A l \in Server, c \in Command : WF_vars(AppendLocal(l, c))
    /\ \A l, f \in Server, i \in 1..MaxSlot : WF_vars(SendAppend(l, f, i))
    /\ \A f, l \in Server, t \in Term, i \in 1..MaxSlot :
         WF_vars(HandleAppend(f, l, t, i))
    /\ \A l \in Server, i \in 1..MaxSlot : WF_vars(Commit(l, i))

Spec == Init /\ [][Next]_vars /\ Fairness

ElectionSafety ==
    \A t \in Term :
      Cardinality({e \in elections : e.term = t}) <= 1

LogMatching ==
    \A a, b \in Server :
      \A i \in 1..Min2(Len(log[a]), Len(log[b])) :
        log[a][i].term = log[b][i].term =>
          SubSeq(log[a], 1, i) = SubSeq(log[b], 1, i)

LeaderCompleteness ==
    \A r \in committed, e \in elections :
      e.term > r.term =>
        /\ Len(e.log) >= r.index
        /\ e.log[r.index] = [term |-> r.term, cmd |-> r.cmd]

CurrentTermCommit ==
    /\ \A x \in commitEvents :
         /\ Len(x.log) >= x.index
         /\ x.log[x.index].term = x.term
         /\ \A j \in 1..x.index :
              [index |-> j, term |-> x.log[j].term,
               cmd |-> x.log[j].cmd] \in committed
    /\ \A r, s \in committed : r.index = s.index => r = s

AppliedSafety ==
    \A n \in Server :
      \A i \in 1..Len(applied[n]) :
        \E r \in committed : r.index = i /\ r.cmd = applied[n][i]

Safety ==
    /\ TypeOK
    /\ ElectionSafety
    /\ LogMatching
    /\ LeaderCompleteness
    /\ CurrentTermCommit
    /\ AppliedSafety

Liveness ==
    \A n \in Server, i \in 1..MaxSlot :
      (n \in up /\ commitIndex[n] >= i) ~>
        (n \notin up \/ Len(applied[n]) >= i)

StateConstraint ==
    /\ \A n \in Server : currentTerm[n] \in Term
    /\ \A n \in Server : Len(log[n]) <= MaxSlot

=============================================================================
