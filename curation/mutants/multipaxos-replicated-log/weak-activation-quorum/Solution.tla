------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, Sequences, TLC

CONSTANTS Acceptor, Leader, Command, Quorum, MaxBallot, MaxSlot, None

Ballot == 0..MaxBallot
Slot == 1..MaxSlot

LeaderBallotRecord == [leader : Leader, bal : Ballot]
ReportRecord ==
    [acc : Acceptor, bal : Ballot, slot : Slot,
     voteBal : {-1} \cup Ballot, voteCmd : Command \cup {None}]
ProposalRecord ==
    [leader : Leader, bal : Ballot, slot : Slot, cmd : Command]
VoteRecord ==
    [acc : Acceptor, bal : Ballot, slot : Slot, cmd : Command]

VARIABLES proposed, ballotOwner, maxBallot, phase1a, reports, active,
          phase2a, votes, learned, applied

vars == <<proposed, ballotOwner, maxBallot, phase1a, reports, active,
          phase2a, votes, learned, applied>>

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
    /\ maxBallot \in [Acceptor -> {-1} \cup Ballot]
    /\ phase1a \subseteq LeaderBallotRecord
    /\ reports \subseteq ReportRecord
    /\ active \subseteq LeaderBallotRecord
    /\ phase2a \subseteq ProposalRecord
    /\ votes \subseteq VoteRecord
    /\ learned \in [Slot -> Command \cup {None}]
    /\ applied \in Seq(Command)
    /\ Len(applied) <= MaxSlot

Init ==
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

RECURSIVE SetMax(_)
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

Propose(c) ==
    /\ c \in Command
    /\ c \notin proposed
    /\ proposed' = proposed \cup {c}
    /\ UNCHANGED <<ballotOwner, maxBallot, phase1a, reports, active,
                   phase2a, votes, learned, applied>>

Phase1a(l, b) ==
    /\ l \in Leader
    /\ b \in Ballot
    /\ ballotOwner[b] = l
    /\ [leader |-> l, bal |-> b] \notin phase1a
    /\ phase1a' = phase1a \cup {[leader |-> l, bal |-> b]}
    /\ UNCHANGED <<proposed, ballotOwner, maxBallot, reports, active,
                   phase2a, votes, learned, applied>>

Phase1b(a, b) ==
    /\ a \in Acceptor
    /\ b \in Ballot
    /\ b > maxBallot[a]
    /\ [leader |-> ballotOwner[b], bal |-> b] \in phase1a
    /\ maxBallot' = [maxBallot EXCEPT ![a] = b]
    /\ reports' =
         reports \cup
           {[acc |-> a, bal |-> b, slot |-> s,
             voteBal |-> PriorBallot(a, s),
             voteCmd |-> PriorCommand(a, s)] : s \in Slot}
    /\ UNCHANGED <<proposed, ballotOwner, phase1a, active,
                   phase2a, votes, learned, applied>>

Activate(l, b) ==
    /\ l \in Leader
    /\ b \in Ballot
    /\ ballotOwner[b] = l
    /\ [leader |-> l, bal |-> b] \in phase1a
    /\ [leader |-> l, bal |-> b] \notin active
    /\ \E Q \in Quorum : \E a \in Q : \A s \in Slot : \E r \in reports : r.acc = a /\ r.bal = b /\ r.slot = s
    /\ active' = active \cup {[leader |-> l, bal |-> b]}
    /\ UNCHANGED <<proposed, ballotOwner, maxBallot, phase1a, reports,
                   phase2a, votes, learned, applied>>

Phase2a(l, b, s) ==
    /\ l \in Leader
    /\ b \in Ballot
    /\ s \in Slot
    /\ ballotOwner[b] = l
    /\ [leader |-> l, bal |-> b] \in active
    /\ ~ \E p \in phase2a : p.bal = b /\ p.slot = s
    /\ \E c \in Command :
         /\ SafeAt(b, s, c)
         /\ phase2a' =
              phase2a \cup
                {[leader |-> l, bal |-> b, slot |-> s, cmd |-> c]}
    /\ UNCHANGED <<proposed, ballotOwner, maxBallot, phase1a, reports,
                   active, votes, learned, applied>>

Phase2b(a, s) ==
    /\ a \in Acceptor
    /\ s \in Slot
    /\ \E p \in phase2a :
         /\ p.slot = s
         /\ p.bal = maxBallot[a]
         /\ ~ \E v \in votes :
              v.acc = a /\ v.slot = s /\ v.bal = p.bal
         /\ votes' =
              votes \cup
                {[acc |-> a, bal |-> p.bal, slot |-> s, cmd |-> p.cmd]}
    /\ UNCHANGED <<proposed, ballotOwner, maxBallot, phase1a, reports,
                   active, phase2a, learned, applied>>

Learn(s) ==
    /\ s \in Slot
    /\ learned[s] = None
    /\ \E c \in Command :
         /\ Chosen(s, c)
         /\ learned' = [learned EXCEPT ![s] = c]
    /\ UNCHANGED <<proposed, ballotOwner, maxBallot, phase1a, reports,
                   active, phase2a, votes, applied>>

Apply ==
    /\ Len(applied) < MaxSlot
    /\ LET s == Len(applied) + 1
       IN /\ learned[s] # None
          /\ applied' = Append(applied, learned[s])
    /\ UNCHANGED <<proposed, ballotOwner, maxBallot, phase1a, reports,
                   active, phase2a, votes, learned>>

Stutter == UNCHANGED vars

Next ==
    \/ \E c \in Command : Propose(c)
    \/ \E l \in Leader, b \in Ballot : Phase1a(l, b) \/ Activate(l, b)
    \/ \E a \in Acceptor, b \in Ballot : Phase1b(a, b)
    \/ \E l \in Leader, b \in Ballot, s \in Slot : Phase2a(l, b, s)
    \/ \E a \in Acceptor, s \in Slot : Phase2b(a, s)
    \/ \E s \in Slot : Learn(s)
    \/ Apply
    \/ Stutter

Fairness ==
    /\ \A c \in Command : WF_vars(Propose(c))
    /\ \A l \in Leader, b \in Ballot :
         WF_vars(Phase1a(l, b)) /\ WF_vars(Activate(l, b))
    /\ \A a \in Acceptor, b \in Ballot : WF_vars(Phase1b(a, b))
    /\ \A l \in Leader, b \in Ballot, s \in Slot : WF_vars(Phase2a(l, b, s))
    /\ \A a \in Acceptor, s \in Slot : WF_vars(Phase2b(a, s))
    /\ \A s \in Slot : WF_vars(Learn(s))
    /\ WF_vars(Apply)

Spec == Init /\ [][Next]_vars /\ Fairness

AppliedPrefix ==
    \A i \in 1..Len(applied) :
      /\ learned[i] = applied[i]
      /\ learned[i] # None
      /\ Chosen(i, applied[i])

Safety ==
    /\ TypeOK
    /\ \A s \in Slot : Cardinality(ChosenCommands(s)) <= 1
    /\ \A s \in Slot :
         learned[s] # None => Chosen(s, learned[s])
    /\ \A p \in phase2a : SafeAt(p.bal, p.slot, p.cmd)
    /\ \A v \in votes :
         \E p \in phase2a :
           p.bal = v.bal /\ p.slot = v.slot /\ p.cmd = v.cmd
    /\ \A b \in Ballot, s \in Slot :
         Cardinality({p \in phase2a : p.bal = b /\ p.slot = s}) <= 1
    /\ AppliedPrefix

PrefixReady(k) ==
    \A s \in 1..k : learned[s] # None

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
