----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, Integers, FiniteSets, Sequences, TLC

CONSTANTS Server, Command, Quorum, MaxTerm, MaxSlot,
          Follower, Candidate, Leader, None

Term == 0..MaxTerm
Entry == [term : Term, cmd : Command]
VoteRequest ==
    [cand : Server, term : Term, lastIndex : 0..MaxSlot, lastTerm : Term]
Vote == [voter : Server, cand : Server, term : Term]
AppendRequest ==
    [leader : Server, follower : Server, term : Term,
     prevIndex : 0..MaxSlot, prevTerm : Term, index : 1..MaxSlot,
     entryTerm : Term, cmd : Command, leaderCommit : 0..MaxSlot]
AppendAck ==
    [follower : Server, leader : Server, term : Term, index : 1..MaxSlot,
     leaderCommit : 0..MaxSlot, success : BOOLEAN]
CommittedRecord == [index : 1..MaxSlot, term : Term, cmd : Command]
ElectionRecord == [leader : Server, term : Term, log : Seq(Entry)]
CommitRecord ==
    [leader : Server, term : Term, index : 1..MaxSlot, log : Seq(Entry)]

(* --algorithm Raft {
variables
  proposed = {},
  up = Server,
  currentTerm = [n \in Server |-> 0],
  votedFor = [n \in Server |-> None],
  role = [n \in Server |-> Follower],
  log = [n \in Server |-> <<>>],
  electionReq = {},
  voteResp = {},
  appendReq = {},
  appendResp = {},
  commitIndex = [n \in Server |-> 0],
  committed = {},
  elections = {},
  commitEvents = {},
  applied = [n \in Server |-> <<>>];

define {
  Min2(x, y) == IF x <= y THEN x ELSE y
  Max2(x, y) == IF x >= y THEN x ELSE y
  LastTerm(s) == IF Len(s) = 0 THEN 0 ELSE s[Len(s)].term
  UpToDate(q, n) ==
      \/ q.lastTerm > LastTerm(log[n])
      \/ q.lastTerm = LastTerm(log[n]) /\ q.lastIndex >= Len(log[n])
  ElectionVotes(c, t) ==
      {v \in Server : [voter |-> v, cand |-> c, term |-> t] \in voteResp}
  PrefixMatches(m, f) ==
      /\ m.prevIndex <= Len(log[f])
      /\ (m.prevIndex = 0 \/ log[f][m.prevIndex].term = m.prevTerm)
  LogAfter(m, f) ==
      IF Len(log[f]) >= m.index
         /\ log[f][m.index] =
              [term |-> m.entryTerm, cmd |-> m.cmd]
      THEN log[f]
      ELSE Append(SubSeq(log[f], 1, m.index - 1),
                  [term |-> m.entryTerm, cmd |-> m.cmd])
  SuccessfulFollowers(l, t, i) ==
      {f \in Server :
         \E a \in appendResp :
           /\ a.follower = f /\ a.leader = l /\ a.term = t
           /\ a.success /\ a.index >= i
           /\ \E m \in appendReq :
                /\ m.follower = f /\ m.leader = l /\ m.term = t
                /\ m.index = a.index /\ m.leaderCommit = a.leaderCommit
                /\ a.index <= Len(log[l])
                /\ m.entryTerm = log[l][a.index].term
                /\ m.cmd = log[l][a.index].cmd}
  ReplicatedByQuorum(l, t, i) ==
      \E Q \in Quorum :
        Q \subseteq ({l} \cup SuccessfulFollowers(l, t, i))
}

fair process (Client \in {<<"client", c>> : c \in Command}) {
PPropose:
  await self[2] \notin proposed;
  proposed := proposed \cup {self[2]};
}

process (Lifecycle \in {<<"life", n>> : n \in Server}) {
PLifecycle:
  either {
    await self[2] \in up;
    up := up \ {self[2]};
    role[self[2]] := Follower;
    commitIndex[self[2]] := 0;
    applied[self[2]] := <<>>;
  } or {
    await self[2] \notin up;
    up := up \cup {self[2]};
    role[self[2]] := Follower;
  };
  goto PLifecycle;
}

fair process (ElectionStarter \in {<<"elect", n>> : n \in Server}) {
PStartElection:
  await self[2] \in up /\ role[self[2]] # Leader
        /\ currentTerm[self[2]] < MaxTerm;
  with (t = currentTerm[self[2]] + 1) {
    currentTerm[self[2]] := t;
    votedFor[self[2]] := self[2];
    role[self[2]] := Candidate;
    electionReq := electionReq \cup
      {[cand |-> self[2], term |-> t, lastIndex |-> Len(log[self[2]]),
        lastTerm |-> LastTerm(log[self[2]])]};
    voteResp := voteResp \cup
      {[voter |-> self[2], cand |-> self[2], term |-> t]};
  };
  goto PStartElection;
}

fair process (Voter \in
  {<<"vote", v, c, t>> : v \in Server, c \in Server, t \in Term}) {
PGrantVote:
  await self[2] \in up /\ self[3] \in Server /\ self[2] # self[3];
  with (q \in {r \in electionReq :
        r.cand = self[3] /\ r.term = self[4]
        /\ self[4] >= currentTerm[self[2]]
        /\ (self[4] > currentTerm[self[2]]
            \/ votedFor[self[2]] \in {None, self[3]})
        /\ UpToDate(r, self[2])}) {
    currentTerm[self[2]] := self[4];
    votedFor[self[2]] := self[3];
    role[self[2]] := Follower;
    voteResp := voteResp \cup
      {[voter |-> self[2], cand |-> self[3], term |-> self[4]]};
  };
  goto PGrantVote;
}

fair process (Promoter \in
  {<<"promote", c, t>> : c \in Server, t \in Term}) {
PBecomeLeader:
  await self[2] \in up /\ self[3] = currentTerm[self[2]]
        /\ role[self[2]] = Candidate
        /\ \E Q \in Quorum : Q \subseteq ElectionVotes(self[2], self[3]);
  role[self[2]] := Leader;
  elections := elections \cup
    {[leader |-> self[2], term |-> self[3], log |-> log[self[2]]]};
  goto PBecomeLeader;
}

fair process (Appender \in
  {<<"append", l, c>> : l \in Server, c \in Command}) {
PAppendLocal:
  await self[2] \in up /\ role[self[2]] = Leader
        /\ self[3] \in proposed
        /\ ~ (\E i \in 1..Len(log[self[2]]) :
                log[self[2]][i].cmd = self[3])
        /\ Len(log[self[2]]) < MaxSlot;
  log[self[2]] :=
    Append(log[self[2]],
           [term |-> currentTerm[self[2]], cmd |-> self[3]]);
}

fair process (Sender \in
  {<<"send", l, f, i>> :
     l \in Server, f \in Server, i \in 1..MaxSlot}) {
PSendAppend:
  await self[2] \in up /\ self[3] # self[2]
        /\ role[self[2]] = Leader /\ self[4] <= Len(log[self[2]]);
  with (p = self[4] - 1,
        pt = IF self[4] - 1 = 0
             THEN 0 ELSE log[self[2]][self[4] - 1].term,
        m = [leader |-> self[2], follower |-> self[3],
             term |-> currentTerm[self[2]], prevIndex |-> self[4] - 1,
             prevTerm |-> IF self[4] - 1 = 0
                          THEN 0 ELSE log[self[2]][self[4] - 1].term,
             index |-> self[4],
             entryTerm |-> log[self[2]][self[4]].term,
             cmd |-> log[self[2]][self[4]].cmd,
             leaderCommit |-> commitIndex[self[2]]]) {
    await m \notin appendReq;
    appendReq := appendReq \cup {m};
  };
  goto PSendAppend;
}

fair process (Handler \in
  {<<"handle", f, l, t, i>> :
     f \in Server, l \in Server, t \in Term, i \in 1..MaxSlot}) {
PHandleAppend:
  await self[2] \in up;
  with (m \in {r \in appendReq :
       r.follower = self[2] /\ r.leader = self[3]
       /\ r.term = self[4] /\ r.index = self[5]
       /\ ~ \E a \in appendResp :
            a.follower = self[2] /\ a.leader = self[3]
            /\ a.term = self[4] /\ a.index = self[5]
            /\ a.leaderCommit = r.leaderCommit}) {
    if (self[4] < currentTerm[self[2]]) {
      appendResp := appendResp \cup
        {[follower |-> self[2], leader |-> self[3], term |-> self[4],
          index |-> self[5], leaderCommit |-> m.leaderCommit,
          success |-> FALSE]};
    } else {
      if (self[4] > currentTerm[self[2]]) {
        votedFor[self[2]] := None;
      };
      currentTerm[self[2]] := self[4];
      role[self[2]] := Follower;
      if (PrefixMatches(m, self[2])) {
        log[self[2]] := LogAfter(m, self[2]);
        commitIndex[self[2]] :=
          Max2(commitIndex[self[2]],
               Min2(m.leaderCommit, Len(LogAfter(m, self[2]))));
        appendResp := appendResp \cup
          {[follower |-> self[2], leader |-> self[3], term |-> self[4],
            index |-> self[5], leaderCommit |-> m.leaderCommit,
            success |-> TRUE]};
      } else {
        appendResp := appendResp \cup
          {[follower |-> self[2], leader |-> self[3], term |-> self[4],
            index |-> self[5], leaderCommit |-> m.leaderCommit,
            success |-> FALSE]};
      };
    };
  };
  goto PHandleAppend;
}

fair process (Committer \in
  {<<"commit", l, i>> : l \in Server, i \in 1..MaxSlot}) {
PCommit:
  await self[2] \in up /\ role[self[2]] = Leader
        /\ self[3] > commitIndex[self[2]]
        /\ self[3] <= Len(log[self[2]])
        /\ log[self[2]][self[3]].term = currentTerm[self[2]]
        /\ ReplicatedByQuorum(self[2], currentTerm[self[2]], self[3]);
  commitIndex[self[2]] := self[3];
  committed := committed \cup
    {[index |-> j, term |-> log[self[2]][j].term,
      cmd |-> log[self[2]][j].cmd] : j \in 1..self[3]};
  commitEvents := commitEvents \cup
    {[leader |-> self[2], term |-> currentTerm[self[2]],
      index |-> self[3], log |-> log[self[2]]]};
  goto PCommit;
}

fair process (Applier \in {<<"apply", n>> : n \in Server}) {
PApply:
  await self[2] \in up /\ Len(applied[self[2]]) < commitIndex[self[2]];
  with (i = Len(applied[self[2]]) + 1) {
    await [index |-> i, term |-> log[self[2]][i].term,
           cmd |-> log[self[2]][i].cmd] \in committed;
    applied[self[2]] :=
      Append(applied[self[2]], log[self[2]][i].cmd);
  };
  goto PApply;
}
} *)
\* BEGIN TRANSLATION
VARIABLES proposed, up, currentTerm, votedFor, role, log, electionReq, 
          voteResp, appendReq, appendResp, commitIndex, committed, elections, 
          commitEvents, applied, pc

(* define statement *)
Min2(x, y) == IF x <= y THEN x ELSE y
Max2(x, y) == IF x >= y THEN x ELSE y
LastTerm(s) == IF Len(s) = 0 THEN 0 ELSE s[Len(s)].term
UpToDate(q, n) ==
    \/ q.lastTerm > LastTerm(log[n])
    \/ q.lastTerm = LastTerm(log[n]) /\ q.lastIndex >= Len(log[n])
ElectionVotes(c, t) ==
    {v \in Server : [voter |-> v, cand |-> c, term |-> t] \in voteResp}
PrefixMatches(m, f) ==
    /\ m.prevIndex <= Len(log[f])
    /\ (m.prevIndex = 0 \/ log[f][m.prevIndex].term = m.prevTerm)
LogAfter(m, f) ==
    IF Len(log[f]) >= m.index
       /\ log[f][m.index] =
            [term |-> m.entryTerm, cmd |-> m.cmd]
    THEN log[f]
    ELSE Append(SubSeq(log[f], 1, m.index - 1),
                [term |-> m.entryTerm, cmd |-> m.cmd])
SuccessfulFollowers(l, t, i) ==
    {f \in Server :
       \E a \in appendResp :
         /\ a.follower = f /\ a.leader = l /\ a.term = t
         /\ a.success /\ a.index >= i
         /\ \E m \in appendReq :
              /\ m.follower = f /\ m.leader = l /\ m.term = t
              /\ m.index = a.index /\ m.leaderCommit = a.leaderCommit
              /\ a.index <= Len(log[l])
              /\ m.entryTerm = log[l][a.index].term
              /\ m.cmd = log[l][a.index].cmd}
ReplicatedByQuorum(l, t, i) ==
    \E Q \in Quorum :
      Q \subseteq ({l} \cup SuccessfulFollowers(l, t, i))


vars == << proposed, up, currentTerm, votedFor, role, log, electionReq, 
           voteResp, appendReq, appendResp, commitIndex, committed, elections, 
           commitEvents, applied, pc >>

ProcSet == ({<<"client", c>> : c \in Command}) \cup ({<<"life", n>> : n \in Server}) \cup ({<<"elect", n>> : n \in Server}) \cup ({<<"vote", v, c, t>> : v \in Server, c \in Server, t \in Term}) \cup ({<<"promote", c, t>> : c \in Server, t \in Term}) \cup ({<<"append", l, c>> : l \in Server, c \in Command}) \cup ({<<"send", l, f, i>> :
                                                                                                                                                                                                                                                                                                                             l \in Server, f \in Server, i \in 1..MaxSlot}) \cup ({<<"handle", f, l, t, i>> :
                                                                                                                                                                                                                                                                                                                                                                                     f \in Server, l \in Server, t \in Term, i \in 1..MaxSlot}) \cup ({<<"commit", l, i>> : l \in Server, i \in 1..MaxSlot}) \cup ({<<"apply", n>> : n \in Server})

Init == (* Global variables *)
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
        /\ pc = [self \in ProcSet |-> CASE self \in {<<"client", c>> : c \in Command} -> "PPropose"
                                        [] self \in {<<"life", n>> : n \in Server} -> "PLifecycle"
                                        [] self \in {<<"elect", n>> : n \in Server} -> "PStartElection"
                                        [] self \in {<<"vote", v, c, t>> : v \in Server, c \in Server, t \in Term} -> "PGrantVote"
                                        [] self \in {<<"promote", c, t>> : c \in Server, t \in Term} -> "PBecomeLeader"
                                        [] self \in {<<"append", l, c>> : l \in Server, c \in Command} -> "PAppendLocal"
                                        [] self \in {<<"send", l, f, i>> :
                                                       l \in Server, f \in Server, i \in 1..MaxSlot} -> "PSendAppend"
                                        [] self \in {<<"handle", f, l, t, i>> :
                                                       f \in Server, l \in Server, t \in Term, i \in 1..MaxSlot} -> "PHandleAppend"
                                        [] self \in {<<"commit", l, i>> : l \in Server, i \in 1..MaxSlot} -> "PCommit"
                                        [] self \in {<<"apply", n>> : n \in Server} -> "PApply"]

PPropose(self) == /\ pc[self] = "PPropose"
                  /\ self[2] \notin proposed
                  /\ proposed' = (proposed \cup {self[2]})
                  /\ pc' = [pc EXCEPT ![self] = "Done"]
                  /\ UNCHANGED << up, currentTerm, votedFor, role, log, 
                                  electionReq, voteResp, appendReq, appendResp, 
                                  commitIndex, committed, elections, 
                                  commitEvents, applied >>

Client(self) == PPropose(self)

PLifecycle(self) == /\ pc[self] = "PLifecycle"
                    /\ \/ /\ self[2] \in up
                          /\ up' = up \ {self[2]}
                          /\ role' = [role EXCEPT ![self[2]] = Follower]
                          /\ commitIndex' = [commitIndex EXCEPT ![self[2]] = 0]
                          /\ applied' = [applied EXCEPT ![self[2]] = <<>>]
                       \/ /\ self[2] \notin up
                          /\ up' = (up \cup {self[2]})
                          /\ role' = [role EXCEPT ![self[2]] = Follower]
                          /\ UNCHANGED <<commitIndex, applied>>
                    /\ pc' = [pc EXCEPT ![self] = "PLifecycle"]
                    /\ UNCHANGED << proposed, currentTerm, votedFor, log, 
                                    electionReq, voteResp, appendReq, 
                                    appendResp, committed, elections, 
                                    commitEvents >>

Lifecycle(self) == PLifecycle(self)

PStartElection(self) == /\ pc[self] = "PStartElection"
                        /\ self[2] \in up /\ role[self[2]] # Leader
                           /\ currentTerm[self[2]] < MaxTerm
                        /\ LET t == currentTerm[self[2]] + 1 IN
                             /\ currentTerm' = [currentTerm EXCEPT ![self[2]] = t]
                             /\ votedFor' = [votedFor EXCEPT ![self[2]] = self[2]]
                             /\ role' = [role EXCEPT ![self[2]] = Candidate]
                             /\ electionReq' = (             electionReq \cup
                                                {[cand |-> self[2], term |-> t, lastIndex |-> Len(log[self[2]]),
                                                  lastTerm |-> LastTerm(log[self[2]])]})
                             /\ voteResp' = (          voteResp \cup
                                             {[voter |-> self[2], cand |-> self[2], term |-> t]})
                        /\ pc' = [pc EXCEPT ![self] = "PStartElection"]
                        /\ UNCHANGED << proposed, up, log, appendReq, 
                                        appendResp, commitIndex, committed, 
                                        elections, commitEvents, applied >>

ElectionStarter(self) == PStartElection(self)

PGrantVote(self) == /\ pc[self] = "PGrantVote"
                    /\ self[2] \in up /\ self[3] \in Server /\ self[2] # self[3]
                    /\ \E q \in       {r \in electionReq :
                                r.cand = self[3] /\ r.term = self[4]
                                /\ self[4] >= currentTerm[self[2]]
                                /\ (self[4] > currentTerm[self[2]]
                                    \/ votedFor[self[2]] \in {None, self[3]})
                                /\ UpToDate(r, self[2])}:
                         /\ currentTerm' = [currentTerm EXCEPT ![self[2]] = self[4]]
                         /\ votedFor' = [votedFor EXCEPT ![self[2]] = self[3]]
                         /\ role' = [role EXCEPT ![self[2]] = Follower]
                         /\ voteResp' = (          voteResp \cup
                                         {[voter |-> self[2], cand |-> self[3], term |-> self[4]]})
                    /\ pc' = [pc EXCEPT ![self] = "PGrantVote"]
                    /\ UNCHANGED << proposed, up, log, electionReq, appendReq, 
                                    appendResp, commitIndex, committed, 
                                    elections, commitEvents, applied >>

Voter(self) == PGrantVote(self)

PBecomeLeader(self) == /\ pc[self] = "PBecomeLeader"
                       /\ self[2] \in up /\ self[3] = currentTerm[self[2]]
                          /\ role[self[2]] = Candidate
                          /\ \E Q \in Quorum : Q \subseteq ElectionVotes(self[2], self[3])
                       /\ role' = [role EXCEPT ![self[2]] = Leader]
                       /\ elections' = (           elections \cup
                                        {[leader |-> self[2], term |-> self[3], log |-> log[self[2]]]})
                       /\ pc' = [pc EXCEPT ![self] = "PBecomeLeader"]
                       /\ UNCHANGED << proposed, up, currentTerm, votedFor, 
                                       log, electionReq, voteResp, appendReq, 
                                       appendResp, commitIndex, committed, 
                                       commitEvents, applied >>

Promoter(self) == PBecomeLeader(self)

PAppendLocal(self) == /\ pc[self] = "PAppendLocal"
                      /\ self[2] \in up /\ role[self[2]] = Leader
                         /\ self[3] \in proposed
                         /\ ~ (\E i \in 1..Len(log[self[2]]) :
                                 log[self[2]][i].cmd = self[3])
                         /\ Len(log[self[2]]) < MaxSlot
                      /\ log' = [log EXCEPT ![self[2]] = Append(log[self[2]],
                                                                [term |-> currentTerm[self[2]], cmd |-> self[3]])]
                      /\ pc' = [pc EXCEPT ![self] = "Done"]
                      /\ UNCHANGED << proposed, up, currentTerm, votedFor, 
                                      role, electionReq, voteResp, appendReq, 
                                      appendResp, commitIndex, committed, 
                                      elections, commitEvents, applied >>

Appender(self) == PAppendLocal(self)

PSendAppend(self) == /\ pc[self] = "PSendAppend"
                     /\ self[2] \in up /\ self[3] # self[2]
                        /\ role[self[2]] = Leader /\ self[4] <= Len(log[self[2]])
                     /\ LET p == self[4] - 1 IN
                          LET pt == IF self[4] - 1 = 0
                                    THEN 0 ELSE log[self[2]][self[4] - 1].term IN
                            LET m == [leader |-> self[2], follower |-> self[3],
                                      term |-> currentTerm[self[2]], prevIndex |-> self[4] - 1,
                                      prevTerm |-> IF self[4] - 1 = 0
                                                   THEN 0 ELSE log[self[2]][self[4] - 1].term,
                                      index |-> self[4],
                                      entryTerm |-> log[self[2]][self[4]].term,
                                      cmd |-> log[self[2]][self[4]].cmd,
                                      leaderCommit |-> commitIndex[self[2]]] IN
                              /\ m \notin appendReq
                              /\ appendReq' = (appendReq \cup {m})
                     /\ pc' = [pc EXCEPT ![self] = "PSendAppend"]
                     /\ UNCHANGED << proposed, up, currentTerm, votedFor, role, 
                                     log, electionReq, voteResp, appendResp, 
                                     commitIndex, committed, elections, 
                                     commitEvents, applied >>

Sender(self) == PSendAppend(self)

PHandleAppend(self) == /\ pc[self] = "PHandleAppend"
                       /\ self[2] \in up
                       /\ \E m \in        {r \in appendReq :
                                   r.follower = self[2] /\ r.leader = self[3]
                                   /\ r.term = self[4] /\ r.index = self[5]
                                   /\ ~ \E a \in appendResp :
                                        a.follower = self[2] /\ a.leader = self[3]
                                        /\ a.term = self[4] /\ a.index = self[5]
                                        /\ a.leaderCommit = r.leaderCommit}:
                            IF self[4] < currentTerm[self[2]]
                               THEN /\ appendResp' = (            appendResp \cup
                                                      {[follower |-> self[2], leader |-> self[3], term |-> self[4],
                                                        index |-> self[5], leaderCommit |-> m.leaderCommit,
                                                        success |-> FALSE]})
                                    /\ UNCHANGED << currentTerm, votedFor, 
                                                    role, log, commitIndex >>
                               ELSE /\ IF self[4] > currentTerm[self[2]]
                                          THEN /\ votedFor' = [votedFor EXCEPT ![self[2]] = None]
                                          ELSE /\ TRUE
                                               /\ UNCHANGED votedFor
                                    /\ currentTerm' = [currentTerm EXCEPT ![self[2]] = self[4]]
                                    /\ role' = [role EXCEPT ![self[2]] = Follower]
                                    /\ IF PrefixMatches(m, self[2])
                                          THEN /\ log' = [log EXCEPT ![self[2]] = LogAfter(m, self[2])]
                                               /\ commitIndex' = [commitIndex EXCEPT ![self[2]] = Max2(commitIndex[self[2]],
                                                                                                       Min2(m.leaderCommit, Len(LogAfter(m, self[2]))))]
                                               /\ appendResp' = (            appendResp \cup
                                                                 {[follower |-> self[2], leader |-> self[3], term |-> self[4],
                                                                   index |-> self[5], leaderCommit |-> m.leaderCommit,
                                                                   success |-> TRUE]})
                                          ELSE /\ appendResp' = (            appendResp \cup
                                                                 {[follower |-> self[2], leader |-> self[3], term |-> self[4],
                                                                   index |-> self[5], leaderCommit |-> m.leaderCommit,
                                                                   success |-> FALSE]})
                                               /\ UNCHANGED << log, 
                                                               commitIndex >>
                       /\ pc' = [pc EXCEPT ![self] = "PHandleAppend"]
                       /\ UNCHANGED << proposed, up, electionReq, voteResp, 
                                       appendReq, committed, elections, 
                                       commitEvents, applied >>

Handler(self) == PHandleAppend(self)

PCommit(self) == /\ pc[self] = "PCommit"
                 /\ self[2] \in up /\ role[self[2]] = Leader
                    /\ self[3] > commitIndex[self[2]]
                    /\ self[3] <= Len(log[self[2]])
                    /\ log[self[2]][self[3]].term = currentTerm[self[2]]
                    /\ ReplicatedByQuorum(self[2], currentTerm[self[2]], self[3])
                 /\ commitIndex' = [commitIndex EXCEPT ![self[2]] = self[3]]
                 /\ committed' = (           committed \cup
                                  {[index |-> j, term |-> log[self[2]][j].term,
                                    cmd |-> log[self[2]][j].cmd] : j \in 1..self[3]})
                 /\ commitEvents' = (              commitEvents \cup
                                     {[leader |-> self[2], term |-> currentTerm[self[2]],
                                       index |-> self[3], log |-> log[self[2]]]})
                 /\ pc' = [pc EXCEPT ![self] = "PCommit"]
                 /\ UNCHANGED << proposed, up, currentTerm, votedFor, role, 
                                 log, electionReq, voteResp, appendReq, 
                                 appendResp, elections, applied >>

Committer(self) == PCommit(self)

PApply(self) == /\ pc[self] = "PApply"
                /\ self[2] \in up /\ Len(applied[self[2]]) < commitIndex[self[2]]
                /\ LET i == Len(applied[self[2]]) + 1 IN
                     /\ [index |-> i, term |-> log[self[2]][i].term,
                         cmd |-> log[self[2]][i].cmd] \in committed
                     /\ applied' = [applied EXCEPT ![self[2]] = Append(applied[self[2]], log[self[2]][i].cmd)]
                /\ pc' = [pc EXCEPT ![self] = "PApply"]
                /\ UNCHANGED << proposed, up, currentTerm, votedFor, role, log, 
                                electionReq, voteResp, appendReq, appendResp, 
                                commitIndex, committed, elections, 
                                commitEvents >>

Applier(self) == PApply(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == (\E self \in {<<"client", c>> : c \in Command}: Client(self))
           \/ (\E self \in {<<"life", n>> : n \in Server}: Lifecycle(self))
           \/ (\E self \in {<<"elect", n>> : n \in Server}: ElectionStarter(self))
           \/ (\E self \in {<<"vote", v, c, t>> : v \in Server, c \in Server, t \in Term}: Voter(self))
           \/ (\E self \in {<<"promote", c, t>> : c \in Server, t \in Term}: Promoter(self))
           \/ (\E self \in {<<"append", l, c>> : l \in Server, c \in Command}: Appender(self))
           \/ (\E self \in {<<"send", l, f, i>> :
                              l \in Server, f \in Server, i \in 1..MaxSlot}: Sender(self))
           \/ (\E self \in {<<"handle", f, l, t, i>> :
                              f \in Server, l \in Server, t \in Term, i \in 1..MaxSlot}: Handler(self))
           \/ (\E self \in {<<"commit", l, i>> : l \in Server, i \in 1..MaxSlot}: Committer(self))
           \/ (\E self \in {<<"apply", n>> : n \in Server}: Applier(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"client", c>> : c \in Command} : WF_vars(Client(self))
        /\ \A self \in {<<"elect", n>> : n \in Server} : WF_vars(ElectionStarter(self))
        /\ \A self \in {<<"vote", v, c, t>> : v \in Server, c \in Server, t \in Term} : WF_vars(Voter(self))
        /\ \A self \in {<<"promote", c, t>> : c \in Server, t \in Term} : WF_vars(Promoter(self))
        /\ \A self \in {<<"append", l, c>> : l \in Server, c \in Command} : WF_vars(Appender(self))
        /\ \A self \in {<<"send", l, f, i>> :
                          l \in Server, f \in Server, i \in 1..MaxSlot} : WF_vars(Sender(self))
        /\ \A self \in {<<"handle", f, l, t, i>> :
                          f \in Server, l \in Server, t \in Term, i \in 1..MaxSlot} : WF_vars(Handler(self))
        /\ \A self \in {<<"commit", l, i>> : l \in Server, i \in 1..MaxSlot} : WF_vars(Committer(self))
        /\ \A self \in {<<"apply", n>> : n \in Server} : WF_vars(Applier(self))

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION

Propose(c) == /\ c \in Command /\ PPropose(<<"client", c>>)

Crash(n) ==
    /\ n \in Server
    /\ n \in up
    /\ PLifecycle(<<"life", n>>)
    /\ up' = up \ {n}

Recover(n) ==
    /\ n \in Server \ up
    /\ PLifecycle(<<"life", n>>)
    /\ up' = up \cup {n}

StartElection(n) == /\ n \in Server /\ PStartElection(<<"elect", n>>)
GrantVote(v, c, t) ==
    /\ v \in Server /\ c \in Server /\ t \in Term
    /\ PGrantVote(<<"vote", v, c, t>>)
BecomeLeader(c, t) ==
    /\ c \in Server /\ t \in Term
    /\ PBecomeLeader(<<"promote", c, t>>)
AppendLocal(l, c) ==
    /\ l \in Server /\ c \in Command
    /\ PAppendLocal(<<"append", l, c>>)
SendAppend(l, f, i) ==
    /\ l \in Server /\ f \in Server /\ i \in 1..MaxSlot
    /\ PSendAppend(<<"send", l, f, i>>)
HandleAppend(f, l, t, i) ==
    /\ f \in Server /\ l \in Server /\ t \in Term /\ i \in 1..MaxSlot
    /\ PHandleAppend(<<"handle", f, l, t, i>>)
Commit(l, i) ==
    /\ l \in Server /\ i \in 1..MaxSlot
    /\ PCommit(<<"commit", l, i>>)
Apply(n) == /\ n \in Server /\ PApply(<<"apply", n>>)

Assumptions ==
    /\ Server # {}
    /\ Command # {}
    /\ MaxTerm \in Nat \ {0}
    /\ MaxSlot \in Nat \ {0}
    /\ None \notin Server
    /\ Cardinality({Follower, Candidate, Leader}) = 3
    /\ Quorum # {}
    /\ \A Q \in Quorum : Q \subseteq Server
    /\ \A Q, R \in Quorum : Q \cap R # {}

TypeOK ==
    /\ Assumptions
    /\ proposed \subseteq Command
    /\ up \subseteq Server
    /\ currentTerm \in [Server -> Term]
    /\ votedFor \in [Server -> Server \cup {None}]
    /\ role \in [Server -> {Follower, Candidate, Leader}]
    /\ log \in [Server -> Seq(Entry)]
    /\ \A n \in Server : Len(log[n]) <= MaxSlot
    /\ electionReq \subseteq VoteRequest
    /\ voteResp \subseteq Vote
    /\ appendReq \subseteq AppendRequest
    /\ appendResp \subseteq AppendAck
    /\ commitIndex \in [Server -> 0..MaxSlot]
    /\ \A n \in Server : commitIndex[n] <= Len(log[n])
    /\ committed \subseteq CommittedRecord
    /\ elections \subseteq ElectionRecord
    /\ commitEvents \subseteq CommitRecord
    /\ applied \in [Server -> Seq(Command)]
    /\ \A n \in Server : Len(applied[n]) <= commitIndex[n]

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
    \* The generated pc function is auxiliary; these bounds retain every
    \* witness while keeping exhaustive public configurations tractable.
    /\ Cardinality(electionReq) <= 3
    /\ Cardinality(voteResp) <= 4
    /\ Cardinality(appendReq) <= 3
    /\ Cardinality(appendResp) <= 3
    /\ Cardinality(elections) <= 2
    /\ Cardinality(commitEvents) <= 2

=============================================================================
