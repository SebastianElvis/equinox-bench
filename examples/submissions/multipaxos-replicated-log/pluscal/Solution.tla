------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, Sequences, TLC

CONSTANTS Acceptor, Leader, Command, Quorum, MaxBallot, MaxSlot, None

Ballot == 0..MaxBallot
Slot == 1..MaxSlot
MaybeBallot == {-1} \cup Ballot
MaybeCommand == Command \cup {None}
LeaderBallotRecord == [leader : Leader, bal : Ballot]
ReportRecord ==
    [acc : Acceptor, bal : Ballot, slot : Slot,
     voteBal : MaybeBallot, voteCmd : MaybeCommand]
ProposalRecord ==
    [leader : Leader, bal : Ballot, slot : Slot, cmd : Command]
VoteRecord ==
    [acc : Acceptor, bal : Ballot, slot : Slot, cmd : Command]

(* --algorithm MultiPaxos {
variables
  proposed = {},
  ballotOwner \in [Ballot -> Leader],
  maxBallot = [a \in Acceptor |-> -1],
  phase1a = {},
  reports = {},
  active = {},
  phase2a = {},
  votes = {},
  learned = [s \in Slot |-> None],
  applied = <<>>;

define {
  SetMax(xs) ==
      IF xs = {} THEN -1
      ELSE CHOOSE x \in xs : \A y \in xs : y <= x
  PriorVotes(a, s) == {v \in votes : v.acc = a /\ v.slot = s}
  PriorBallot(a, s) == SetMax({v.bal : v \in PriorVotes(a, s)})
  PriorCommand(a, s) ==
      IF PriorBallot(a, s) = -1
      THEN None
      ELSE CHOOSE c \in Command :
             [acc |-> a, bal |-> PriorBallot(a, s), slot |-> s, cmd |-> c]
               \in votes
  BallotReports(Q, b, s) ==
      {r \in reports : r.acc \in Q /\ r.bal = b /\ r.slot = s}
  CompleteReports(Q, b) ==
      /\ Q \in Quorum
      /\ \A a \in Q, s \in Slot :
           \E r \in reports :
             r.acc = a /\ r.bal = b /\ r.slot = s
  HighestReportedBallot(Q, b, s) ==
      SetMax({r.voteBal : r \in BallotReports(Q, b, s)})
  SafeForQuorum(Q, b, s, c) ==
      /\ CompleteReports(Q, b)
      /\ LET highest == HighestReportedBallot(Q, b, s)
         IN IF highest = -1
            THEN c \in proposed
            ELSE \E r \in BallotReports(Q, b, s) :
                   r.voteBal = highest /\ r.voteCmd = c
  SafeAt(b, s, c) == \E Q \in Quorum : SafeForQuorum(Q, b, s, c)
  ChosenAt(s, b, c) ==
      \E Q \in Quorum :
        \A a \in Q :
          [acc |-> a, bal |-> b, slot |-> s, cmd |-> c] \in votes
  Chosen(s, c) == \E b \in Ballot : ChosenAt(s, b, c)
  ChosenCommands(s) == {c \in Command : Chosen(s, c)}
}

fair process (Client \in {<<"client", c>> : c \in Command}) {
Submit:
  await self[2] \notin proposed;
  proposed := proposed \cup {self[2]};
}

fair process (ScoutStart \in
    {<<"p1a", l, b>> : l \in Leader, b \in Ballot}) {
Start:
  await ballotOwner[self[3]] = self[2] /\
        [leader |-> self[2], bal |-> self[3]] \notin phase1a;
  phase1a := phase1a \cup
    {[leader |-> self[2], bal |-> self[3]]};
}

fair process (Promiser \in
    {<<"p1b", a, b>> : a \in Acceptor, b \in Ballot}) {
PromiseStep:
  await self[3] > maxBallot[self[2]] /\
        [leader |-> ballotOwner[self[3]], bal |-> self[3]] \in phase1a;
  maxBallot[self[2]] := self[3];
  reports := reports \cup
    {[acc |-> self[2], bal |-> self[3], slot |-> s,
      voteBal |-> PriorBallot(self[2], s),
      voteCmd |-> PriorCommand(self[2], s)] : s \in Slot};
}

fair process (Activator \in
    {<<"activate", l, b>> : l \in Leader, b \in Ballot}) {
ActivateStep:
  await ballotOwner[self[3]] = self[2] /\
        [leader |-> self[2], bal |-> self[3]] \in phase1a /\
        [leader |-> self[2], bal |-> self[3]] \notin active /\
        \E Q \in Quorum : CompleteReports(Q, self[3]);
  active := active \cup
    {[leader |-> self[2], bal |-> self[3]]};
}

fair process (Commander \in
    {<<"p2a", l, b, s>> :
      l \in Leader, b \in Ballot, s \in Slot}) {
ProposeStep:
  await ballotOwner[self[3]] = self[2] /\
        [leader |-> self[2], bal |-> self[3]] \in active /\
        ~ \E p \in phase2a : p.bal = self[3] /\ p.slot = self[4];
  with (c \in {x \in Command : SafeAt(self[3], self[4], x)}) {
    phase2a := phase2a \cup
      {[leader |-> self[2], bal |-> self[3],
        slot |-> self[4], cmd |-> c]};
  };
}

fair process (Voter \in
    {<<"p2b", a, s>> : a \in Acceptor, s \in Slot}) {
VoteStep:
  with (p \in {x \in phase2a :
      x.slot = self[3] /\ x.bal = maxBallot[self[2]] /\
      ~ \E v \in votes :
        v.acc = self[2] /\ v.slot = self[3] /\ v.bal = x.bal}) {
    votes := votes \cup
      {[acc |-> self[2], bal |-> p.bal,
        slot |-> self[3], cmd |-> p.cmd]};
  };
  goto VoteStep;
}

fair process (Learner \in {<<"learn", s>> : s \in Slot}) {
LearnStep:
  await learned[self[2]] = None;
  with (c \in {x \in Command : Chosen(self[2], x)}) {
    learned[self[2]] := c;
  };
}

fair process (Applier = <<"apply">>) {
ApplyStep:
  await Len(applied) < MaxSlot /\
        learned[Len(applied) + 1] # None;
  applied := Append(applied, learned[Len(applied) + 1]);
  goto ApplyStep;
}

process (Stuttering = <<"stutter">>) {
Idle:
  skip;
  goto Idle;
}
} *)

\* BEGIN TRANSLATION
VARIABLES proposed, ballotOwner, maxBallot, phase1a, reports, active, phase2a, 
          votes, learned, applied, pc

(* define statement *)
SetMax(xs) ==
    IF xs = {} THEN -1
    ELSE CHOOSE x \in xs : \A y \in xs : y <= x
PriorVotes(a, s) == {v \in votes : v.acc = a /\ v.slot = s}
PriorBallot(a, s) == SetMax({v.bal : v \in PriorVotes(a, s)})
PriorCommand(a, s) ==
    IF PriorBallot(a, s) = -1
    THEN None
    ELSE CHOOSE c \in Command :
           [acc |-> a, bal |-> PriorBallot(a, s), slot |-> s, cmd |-> c]
             \in votes
BallotReports(Q, b, s) ==
    {r \in reports : r.acc \in Q /\ r.bal = b /\ r.slot = s}
CompleteReports(Q, b) ==
    /\ Q \in Quorum
    /\ \A a \in Q, s \in Slot :
         \E r \in reports :
           r.acc = a /\ r.bal = b /\ r.slot = s
HighestReportedBallot(Q, b, s) ==
    SetMax({r.voteBal : r \in BallotReports(Q, b, s)})
SafeForQuorum(Q, b, s, c) ==
    /\ CompleteReports(Q, b)
    /\ LET highest == HighestReportedBallot(Q, b, s)
       IN IF highest = -1
          THEN c \in proposed
          ELSE \E r \in BallotReports(Q, b, s) :
                 r.voteBal = highest /\ r.voteCmd = c
SafeAt(b, s, c) == \E Q \in Quorum : SafeForQuorum(Q, b, s, c)
ChosenAt(s, b, c) ==
    \E Q \in Quorum :
      \A a \in Q :
        [acc |-> a, bal |-> b, slot |-> s, cmd |-> c] \in votes
Chosen(s, c) == \E b \in Ballot : ChosenAt(s, b, c)
ChosenCommands(s) == {c \in Command : Chosen(s, c)}


vars == << proposed, ballotOwner, maxBallot, phase1a, reports, active, 
           phase2a, votes, learned, applied, pc >>

ProcSet == ({<<"client", c>> : c \in Command}) \cup ({<<"p1a", l, b>> : l \in Leader, b \in Ballot}) \cup ({<<"p1b", a, b>> : a \in Acceptor, b \in Ballot}) \cup ({<<"activate", l, b>> : l \in Leader, b \in Ballot}) \cup ({<<"p2a", l, b, s>> :
                                                                                                                                                                                                                                l \in Leader, b \in Ballot, s \in Slot}) \cup ({<<"p2b", a, s>> : a \in Acceptor, s \in Slot}) \cup ({<<"learn", s>> : s \in Slot}) \cup {<<"apply">>} \cup {<<"stutter">>}

Init == (* Global variables *)
        /\ proposed = {}
        /\ ballotOwner \in [Ballot -> Leader]
        /\ maxBallot = [a \in Acceptor |-> -1]
        /\ phase1a = {}
        /\ reports = {}
        /\ active = {}
        /\ phase2a = {}
        /\ votes = {}
        /\ learned = [s \in Slot |-> None]
        /\ applied = <<>>
        /\ pc = [self \in ProcSet |-> CASE self \in {<<"client", c>> : c \in Command} -> "Submit"
                                        [] self \in {<<"p1a", l, b>> : l \in Leader, b \in Ballot} -> "Start"
                                        [] self \in {<<"p1b", a, b>> : a \in Acceptor, b \in Ballot} -> "PromiseStep"
                                        [] self \in {<<"activate", l, b>> : l \in Leader, b \in Ballot} -> "ActivateStep"
                                        [] self \in {<<"p2a", l, b, s>> :
                                                      l \in Leader, b \in Ballot, s \in Slot} -> "ProposeStep"
                                        [] self \in {<<"p2b", a, s>> : a \in Acceptor, s \in Slot} -> "VoteStep"
                                        [] self \in {<<"learn", s>> : s \in Slot} -> "LearnStep"
                                        [] self = <<"apply">> -> "ApplyStep"
                                        [] self = <<"stutter">> -> "Idle"]

Submit(self) == /\ pc[self] = "Submit"
                /\ self[2] \notin proposed
                /\ proposed' = (proposed \cup {self[2]})
                /\ pc' = [pc EXCEPT ![self] = "Done"]
                /\ UNCHANGED << ballotOwner, maxBallot, phase1a, reports, 
                                active, phase2a, votes, learned, applied >>

Client(self) == Submit(self)

Start(self) == /\ pc[self] = "Start"
               /\ ballotOwner[self[3]] = self[2] /\
                  [leader |-> self[2], bal |-> self[3]] \notin phase1a
               /\ phase1a' = (         phase1a \cup
                              {[leader |-> self[2], bal |-> self[3]]})
               /\ pc' = [pc EXCEPT ![self] = "Done"]
               /\ UNCHANGED << proposed, ballotOwner, maxBallot, reports, 
                               active, phase2a, votes, learned, applied >>

ScoutStart(self) == Start(self)

PromiseStep(self) == /\ pc[self] = "PromiseStep"
                     /\ self[3] > maxBallot[self[2]] /\
                        [leader |-> ballotOwner[self[3]], bal |-> self[3]] \in phase1a
                     /\ maxBallot' = [maxBallot EXCEPT ![self[2]] = self[3]]
                     /\ reports' = (         reports \cup
                                    {[acc |-> self[2], bal |-> self[3], slot |-> s,
                                      voteBal |-> PriorBallot(self[2], s),
                                      voteCmd |-> PriorCommand(self[2], s)] : s \in Slot})
                     /\ pc' = [pc EXCEPT ![self] = "Done"]
                     /\ UNCHANGED << proposed, ballotOwner, phase1a, active, 
                                     phase2a, votes, learned, applied >>

Promiser(self) == PromiseStep(self)

ActivateStep(self) == /\ pc[self] = "ActivateStep"
                      /\ ballotOwner[self[3]] = self[2] /\
                         [leader |-> self[2], bal |-> self[3]] \in phase1a /\
                         [leader |-> self[2], bal |-> self[3]] \notin active /\
                         \E Q \in Quorum : CompleteReports(Q, self[3])
                      /\ active' = (        active \cup
                                    {[leader |-> self[2], bal |-> self[3]]})
                      /\ pc' = [pc EXCEPT ![self] = "Done"]
                      /\ UNCHANGED << proposed, ballotOwner, maxBallot, 
                                      phase1a, reports, phase2a, votes, 
                                      learned, applied >>

Activator(self) == ActivateStep(self)

ProposeStep(self) == /\ pc[self] = "ProposeStep"
                     /\ ballotOwner[self[3]] = self[2] /\
                        [leader |-> self[2], bal |-> self[3]] \in active /\
                        ~ \E p \in phase2a : p.bal = self[3] /\ p.slot = self[4]
                     /\ \E c \in {x \in Command : SafeAt(self[3], self[4], x)}:
                          phase2a' = (         phase2a \cup
                                      {[leader |-> self[2], bal |-> self[3],
                                        slot |-> self[4], cmd |-> c]})
                     /\ pc' = [pc EXCEPT ![self] = "Done"]
                     /\ UNCHANGED << proposed, ballotOwner, maxBallot, phase1a, 
                                     reports, active, votes, learned, applied >>

Commander(self) == ProposeStep(self)

VoteStep(self) == /\ pc[self] = "VoteStep"
                  /\ \E p \in         {x \in phase2a :
                              x.slot = self[3] /\ x.bal = maxBallot[self[2]] /\
                              ~ \E v \in votes :
                                v.acc = self[2] /\ v.slot = self[3] /\ v.bal = x.bal}:
                       votes' = (       votes \cup
                                 {[acc |-> self[2], bal |-> p.bal,
                                   slot |-> self[3], cmd |-> p.cmd]})
                  /\ pc' = [pc EXCEPT ![self] = "VoteStep"]
                  /\ UNCHANGED << proposed, ballotOwner, maxBallot, phase1a, 
                                  reports, active, phase2a, learned, applied >>

Voter(self) == VoteStep(self)

LearnStep(self) == /\ pc[self] = "LearnStep"
                   /\ learned[self[2]] = None
                   /\ \E c \in {x \in Command : Chosen(self[2], x)}:
                        learned' = [learned EXCEPT ![self[2]] = c]
                   /\ pc' = [pc EXCEPT ![self] = "Done"]
                   /\ UNCHANGED << proposed, ballotOwner, maxBallot, phase1a, 
                                   reports, active, phase2a, votes, applied >>

Learner(self) == LearnStep(self)

ApplyStep == /\ pc[<<"apply">>] = "ApplyStep"
             /\ Len(applied) < MaxSlot /\
                learned[Len(applied) + 1] # None
             /\ applied' = Append(applied, learned[Len(applied) + 1])
             /\ pc' = [pc EXCEPT ![<<"apply">>] = "ApplyStep"]
             /\ UNCHANGED << proposed, ballotOwner, maxBallot, phase1a, 
                             reports, active, phase2a, votes, learned >>

Applier == ApplyStep

Idle == /\ pc[<<"stutter">>] = "Idle"
        /\ TRUE
        /\ pc' = [pc EXCEPT ![<<"stutter">>] = "Idle"]
        /\ UNCHANGED << proposed, ballotOwner, maxBallot, phase1a, reports, 
                        active, phase2a, votes, learned, applied >>

Stuttering == Idle

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == Applier \/ Stuttering
           \/ (\E self \in {<<"client", c>> : c \in Command}: Client(self))
           \/ (\E self \in {<<"p1a", l, b>> : l \in Leader, b \in Ballot}: ScoutStart(self))
           \/ (\E self \in {<<"p1b", a, b>> : a \in Acceptor, b \in Ballot}: Promiser(self))
           \/ (\E self \in {<<"activate", l, b>> : l \in Leader, b \in Ballot}: Activator(self))
           \/ (\E self \in {<<"p2a", l, b, s>> :
                             l \in Leader, b \in Ballot, s \in Slot}: Commander(self))
           \/ (\E self \in {<<"p2b", a, s>> : a \in Acceptor, s \in Slot}: Voter(self))
           \/ (\E self \in {<<"learn", s>> : s \in Slot}: Learner(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"client", c>> : c \in Command} : WF_vars(Client(self))
        /\ \A self \in {<<"p1a", l, b>> : l \in Leader, b \in Ballot} : WF_vars(ScoutStart(self))
        /\ \A self \in {<<"p1b", a, b>> : a \in Acceptor, b \in Ballot} : WF_vars(Promiser(self))
        /\ \A self \in {<<"activate", l, b>> : l \in Leader, b \in Ballot} : WF_vars(Activator(self))
        /\ \A self \in {<<"p2a", l, b, s>> :
                         l \in Leader, b \in Ballot, s \in Slot} : WF_vars(Commander(self))
        /\ \A self \in {<<"p2b", a, s>> : a \in Acceptor, s \in Slot} : WF_vars(Voter(self))
        /\ \A self \in {<<"learn", s>> : s \in Slot} : WF_vars(Learner(self))
        /\ WF_vars(Applier)

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION

Propose(c) == c \in Command /\ Submit(<<"client", c>>)
Phase1a(l, b) ==
    l \in Leader /\ b \in Ballot /\ Start(<<"p1a", l, b>>)
Phase1b(a, b) ==
    a \in Acceptor /\ b \in Ballot /\ PromiseStep(<<"p1b", a, b>>)
Activate(l, b) ==
    l \in Leader /\ b \in Ballot /\ ActivateStep(<<"activate", l, b>>)
Phase2a(l, b, s) ==
    l \in Leader /\ b \in Ballot /\ s \in Slot /\
    ProposeStep(<<"p2a", l, b, s>>)
Phase2b(a, s) ==
    a \in Acceptor /\ s \in Slot /\ VoteStep(<<"p2b", a, s>>)
Learn(s) == s \in Slot /\ LearnStep(<<"learn", s>>)
Apply == ApplyStep

QuorumAssumption ==
    /\ Quorum # {}
    /\ \A Q \in Quorum : Q \subseteq Acceptor
    /\ \A Q1, Q2 \in Quorum : Q1 \cap Q2 # {}

Assumptions ==
    /\ Acceptor # {}
    /\ Leader # {}
    /\ Command # {}
    /\ MaxBallot \in Nat
    /\ MaxSlot \in Nat \ {0}
    /\ None \notin Command
    /\ QuorumAssumption

TypeOK ==
    /\ Assumptions
    /\ proposed \subseteq Command
    /\ ballotOwner \in [Ballot -> Leader]
    /\ maxBallot \in [Acceptor -> MaybeBallot]
    /\ phase1a \subseteq LeaderBallotRecord
    /\ reports \subseteq ReportRecord
    /\ active \subseteq LeaderBallotRecord
    /\ phase2a \subseteq ProposalRecord
    /\ votes \subseteq VoteRecord
    /\ learned \in [Slot -> MaybeCommand]
    /\ applied \in Seq(Command)
    /\ Len(applied) <= MaxSlot

AppliedPrefix ==
    \A i \in 1..Len(applied) :
      /\ learned[i] = applied[i]
      /\ learned[i] # None
      /\ Chosen(i, applied[i])

Safety ==
    /\ TypeOK
    /\ \A s \in Slot : Cardinality(ChosenCommands(s)) <= 1
    /\ \A s \in Slot : learned[s] # None => Chosen(s, learned[s])
    /\ \A p \in phase2a : SafeAt(p.bal, p.slot, p.cmd)
    /\ \A v \in votes :
         \E p \in phase2a :
           p.bal = v.bal /\ p.slot = v.slot /\ p.cmd = v.cmd
    /\ \A b \in Ballot, s \in Slot :
         Cardinality({p \in phase2a : p.bal = b /\ p.slot = s}) <= 1
    /\ AppliedPrefix

PrefixReady(k) == \A s \in 1..k : learned[s] # None
Liveness ==
    /\ \A s \in Slot, c \in Command :
         Chosen(s, c) ~> (learned[s] = c)
    /\ \A k \in Slot : PrefixReady(k) ~> (Len(applied) >= k)

StateConstraint ==
    /\ Len(applied) <= MaxSlot
    /\ \A a \in Acceptor : maxBallot[a] \in {-1} \cup Ballot
    /\ \A r \in reports : r.bal \in Ballot /\ r.slot \in Slot
    /\ \A p \in phase2a : p.bal \in Ballot /\ p.slot \in Slot
    /\ \A v \in votes : v.bal \in Ballot /\ v.slot \in Slot

=============================================================================
