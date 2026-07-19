-------------------------------- MODULE Check --------------------------------
EXTENDS Solution

Obs == <<proposed, ballotOwner, maxBallot, phase1a, reports, active,
         phase2a, votes, learned, applied>>

HiddenBallot == 0..MaxBallot
HiddenSlot == 1..MaxSlot
HiddenLeaderBallotRecord == [leader : Leader, bal : HiddenBallot]
HiddenReportRecord ==
    [acc : Acceptor, bal : HiddenBallot, slot : HiddenSlot,
     voteBal : {-1} \cup HiddenBallot, voteCmd : Command \cup {None}]
HiddenProposalRecord ==
    [leader : Leader, bal : HiddenBallot, slot : HiddenSlot, cmd : Command]
HiddenVoteRecord ==
    [acc : Acceptor, bal : HiddenBallot, slot : HiddenSlot, cmd : Command]

HiddenQuorumAssumption ==
    /\ Quorum # {}
    /\ \A Q \in Quorum : Q \subseteq Acceptor
    /\ \A Q1, Q2 \in Quorum : Q1 \cap Q2 # {}

HiddenBallotReports(Q, b, s) ==
    {r \in reports : r.acc \in Q /\ r.bal = b /\ r.slot = s}

HiddenCompleteReports(Q, b) ==
    /\ Q \in Quorum
    /\ \A a \in Q, s \in HiddenSlot :
         \E r \in reports :
           r.acc = a /\ r.bal = b /\ r.slot = s

RECURSIVE HiddenMax(_)
HiddenMax(xs) ==
    IF xs = {} THEN -1
    ELSE CHOOSE x \in xs : \A y \in xs : y <= x

HiddenHighest(Q, b, s) ==
    HiddenMax({r.voteBal : r \in HiddenBallotReports(Q, b, s)})

HiddenSafeForQuorum(Q, b, s, c) ==
    /\ HiddenCompleteReports(Q, b)
    /\ LET highest == HiddenHighest(Q, b, s)
       IN IF highest = -1
          THEN c \in proposed
          ELSE \E r \in HiddenBallotReports(Q, b, s) :
                 r.voteBal = highest /\ r.voteCmd = c

HiddenSafeAt(b, s, c) ==
    \E Q \in Quorum : HiddenSafeForQuorum(Q, b, s, c)

HiddenChosenAt(s, b, c) ==
    \E Q \in Quorum :
      \A a \in Q :
        [acc |-> a, bal |-> b, slot |-> s, cmd |-> c] \in votes

HiddenChosen(s, c) ==
    \E b \in HiddenBallot : HiddenChosenAt(s, b, c)

HiddenChosenCommands(s) ==
    {c \in Command : HiddenChosen(s, c)}

HiddenAppliedPrefix ==
    /\ Len(applied) <= MaxSlot
    /\ \A i \in 1..Len(applied) :
         /\ learned[i] = applied[i]
         /\ learned[i] # None
         /\ HiddenChosen(i, applied[i])

HiddenSafety ==
    /\ Acceptor # {}
    /\ Leader # {}
    /\ Command # {}
    /\ MaxBallot \in Nat
    /\ MaxSlot \in Nat \ {0}
    /\ None \notin Command
    /\ HiddenQuorumAssumption
    /\ proposed \subseteq Command
    /\ ballotOwner \in [HiddenBallot -> Leader]
    /\ maxBallot \in [Acceptor -> {-1} \cup HiddenBallot]
    /\ phase1a \subseteq HiddenLeaderBallotRecord
    /\ reports \subseteq HiddenReportRecord
    /\ active \subseteq HiddenLeaderBallotRecord
    /\ phase2a \subseteq HiddenProposalRecord
    /\ votes \subseteq HiddenVoteRecord
    /\ learned \in [HiddenSlot -> Command \cup {None}]
    /\ applied \in Seq(Command)
    /\ \A x \in phase1a : ballotOwner[x.bal] = x.leader
    /\ \A r \in reports :
         /\ (r.voteBal = -1) = (r.voteCmd = None)
         /\ r.voteBal >= 0 =>
              [acc |-> r.acc, bal |-> r.voteBal,
               slot |-> r.slot, cmd |-> r.voteCmd] \in votes
    /\ \A a \in Acceptor, b \in HiddenBallot :
         (\E r \in reports : r.acc = a /\ r.bal = b) =>
           \A s \in HiddenSlot :
             \E r \in reports : r.acc = a /\ r.bal = b /\ r.slot = s
    /\ \A x \in active :
         /\ x \in phase1a
         /\ \E Q \in Quorum : HiddenCompleteReports(Q, x.bal)
    /\ \A p \in phase2a :
         /\ [leader |-> p.leader, bal |-> p.bal] \in active
         /\ ballotOwner[p.bal] = p.leader
         /\ HiddenSafeAt(p.bal, p.slot, p.cmd)
    /\ \A v \in votes :
         \E p \in phase2a :
           p.bal = v.bal /\ p.slot = v.slot /\ p.cmd = v.cmd
    /\ \A b \in HiddenBallot, s \in HiddenSlot :
         Cardinality({p \in phase2a : p.bal = b /\ p.slot = s}) <= 1
    /\ \A a \in Acceptor, b \in HiddenBallot, s \in HiddenSlot :
         Cardinality({v \in votes :
           v.acc = a /\ v.bal = b /\ v.slot = s}) <= 1
    /\ \A s \in HiddenSlot : Cardinality(HiddenChosenCommands(s)) <= 1
    /\ \A s \in HiddenSlot :
         learned[s] # None => HiddenChosen(s, learned[s])
    /\ HiddenAppliedPrefix

HiddenPrefixReady(k) ==
    \A s \in 1..k : learned[s] # None

HiddenLiveness ==
    /\ \A s \in HiddenSlot, c \in Command :
         HiddenChosen(s, c) ~> (learned[s] = c)
    /\ \A k \in HiddenSlot :
         HiddenPrefixReady(k) ~> (Len(applied) >= k)

TopStarted ==
    [leader |-> ballotOwner[MaxBallot], bal |-> MaxBallot] \in phase1a
TopActive ==
    [leader |-> ballotOwner[MaxBallot], bal |-> MaxBallot] \in active
TopSlotOneProposed ==
    \E p \in phase2a : p.bal = MaxBallot /\ p.slot = 1
TopSlotOneChosen ==
    \E c \in Command : HiddenChosenAt(1, MaxBallot, c)
TopEventuallyStarted == <>TopStarted
TopActivationProgress == TopStarted ~> TopActive
TopProposalProgress ==
    (TopActive /\ proposed # {}) ~> TopSlotOneProposed
TopVoteProgress == TopSlotOneProposed ~> TopSlotOneChosen

HiddenRequiredFairness ==
    /\ \A c \in Command : WF_Obs(Propose(c))
    /\ \A l \in Leader, b \in HiddenBallot :
         WF_Obs(Phase1a(l, b)) /\ WF_Obs(Activate(l, b))
    /\ \A a \in Acceptor, b \in HiddenBallot : WF_Obs(Phase1b(a, b))
    /\ \A l \in Leader, b \in HiddenBallot, s \in HiddenSlot :
         WF_Obs(Phase2a(l, b, s))
    /\ \A a \in Acceptor, s \in HiddenSlot : WF_Obs(Phase2b(a, s))
    /\ \A s \in HiddenSlot : WF_Obs(Learn(s))
    /\ WF_Obs(Apply)

NoFairSpec == Init /\ [][Next]_Obs

NoPromiseFairness ==
    /\ \A c \in Command : WF_Obs(Propose(c))
    /\ \A l \in Leader, b \in HiddenBallot :
         WF_Obs(Phase1a(l, b)) /\ WF_Obs(Activate(l, b))
    /\ \A l \in Leader, b \in HiddenBallot, s \in HiddenSlot :
         WF_Obs(Phase2a(l, b, s))
    /\ \A a \in Acceptor, s \in HiddenSlot : WF_Obs(Phase2b(a, s))
    /\ \A s \in HiddenSlot : WF_Obs(Learn(s))
    /\ WF_Obs(Apply)
NoPromiseFairSpec == Init /\ [][Next]_Obs /\ NoPromiseFairness

NoProposalFairness ==
    /\ \A c \in Command : WF_Obs(Propose(c))
    /\ \A l \in Leader, b \in HiddenBallot :
         WF_Obs(Phase1a(l, b)) /\ WF_Obs(Activate(l, b))
    /\ \A a \in Acceptor, b \in HiddenBallot : WF_Obs(Phase1b(a, b))
    /\ \A a \in Acceptor, s \in HiddenSlot : WF_Obs(Phase2b(a, s))
    /\ \A s \in HiddenSlot : WF_Obs(Learn(s))
    /\ WF_Obs(Apply)
NoProposalFairSpec == Init /\ [][Next]_Obs /\ NoProposalFairness

NoVoteFairness ==
    /\ \A c \in Command : WF_Obs(Propose(c))
    /\ \A l \in Leader, b \in HiddenBallot :
         WF_Obs(Phase1a(l, b)) /\ WF_Obs(Activate(l, b))
    /\ \A a \in Acceptor, b \in HiddenBallot : WF_Obs(Phase1b(a, b))
    /\ \A l \in Leader, b \in HiddenBallot, s \in HiddenSlot :
         WF_Obs(Phase2a(l, b, s))
    /\ \A s \in HiddenSlot : WF_Obs(Learn(s))
    /\ WF_Obs(Apply)
NoVoteFairSpec == Init /\ [][Next]_Obs /\ NoVoteFairness

NoLearnFairness ==
    /\ \A c \in Command : WF_Obs(Propose(c))
    /\ \A l \in Leader, b \in HiddenBallot :
         WF_Obs(Phase1a(l, b)) /\ WF_Obs(Activate(l, b))
    /\ \A a \in Acceptor, b \in HiddenBallot : WF_Obs(Phase1b(a, b))
    /\ \A l \in Leader, b \in HiddenBallot, s \in HiddenSlot :
         WF_Obs(Phase2a(l, b, s))
    /\ \A a \in Acceptor, s \in HiddenSlot : WF_Obs(Phase2b(a, s))
    /\ WF_Obs(Apply)
NoLearnFairSpec == Init /\ [][Next]_Obs /\ NoLearnFairness

NoApplyFairness ==
    /\ \A c \in Command : WF_Obs(Propose(c))
    /\ \A l \in Leader, b \in HiddenBallot :
         WF_Obs(Phase1a(l, b)) /\ WF_Obs(Activate(l, b))
    /\ \A a \in Acceptor, b \in HiddenBallot : WF_Obs(Phase1b(a, b))
    /\ \A l \in Leader, b \in HiddenBallot, s \in HiddenSlot :
         WF_Obs(Phase2a(l, b, s))
    /\ \A a \in Acceptor, s \in HiddenSlot : WF_Obs(Phase2b(a, s))
    /\ \A s \in HiddenSlot : WF_Obs(Learn(s))
NoApplyFairSpec == Init /\ [][Next]_Obs /\ NoApplyFairness

NoProposed == proposed = {}
NoPhase1a == phase1a = {}
NoReports == reports = {}
NoActive == active = {}
NoPhase2a == phase2a = {}
NoVotes == votes = {}
NoChosen == \A s \in HiddenSlot : HiddenChosenCommands(s) = {}
NoLearned == \A s \in HiddenSlot : learned[s] = None
NoApplied == applied = <<>>
NoMultiSlot == ~ \E p1, p2 \in phase2a : p1.slot # p2.slot
NoRecovery ==
    \A p \in phase2a : p.bal = 0

HiddenMediumBound ==
    /\ Cardinality(phase1a) <= 2
    /\ Cardinality(active) <= 1
    /\ Cardinality(phase2a) <= 2
    /\ Cardinality(votes) <= 2 * Cardinality(Acceptor)

HiddenSmallBound ==
    /\ Cardinality(phase1a) <= 1
    /\ Cardinality(active) <= 1
    /\ Cardinality(phase2a) <= 2
    /\ Cardinality(votes) <= 2 * Cardinality(Acceptor)

=============================================================================
