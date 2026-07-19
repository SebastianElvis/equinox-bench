-------------------------------- MODULE Check -------------------------------
EXTENDS Solution

Obs == <<maxPromised, acceptedBallot, acceptedValue,
         prepareReq, promises, acceptReq, accepted, learned>>

HiddenBallot == 0..MaxBallot
HiddenPromiseRecord ==
    [acc : Acceptor, bal : HiddenBallot,
     prevBal : {-1} \cup HiddenBallot, prevVal : Value \cup {None}]
HiddenProposalRecord == [bal : HiddenBallot, val : Value]
HiddenAcceptedRecord == [acc : Acceptor, bal : HiddenBallot, val : Value]

HiddenQuorumAssumption ==
    /\ Quorum # {}
    /\ \A Q \in Quorum : Q \subseteq Acceptor
    /\ \A Q1, Q2 \in Quorum : Q1 \cap Q2 # {}

HiddenBallotPromises(Q, b) ==
    {m \in promises : m.acc \in Q /\ m.bal = b}

HiddenHasPromiseFromEvery(Q, b) ==
    \A a \in Q : \E m \in HiddenBallotPromises(Q, b) : m.acc = a

HiddenPrior(Q, b) ==
    {m \in HiddenBallotPromises(Q, b) : m.prevBal >= 0}

HiddenSafeForQuorum(Q, b, v) ==
    /\ Q \in Quorum
    /\ HiddenHasPromiseFromEvery(Q, b)
    /\ LET prior == HiddenPrior(Q, b)
       IN \/ prior = {}
          \/ \E m \in prior :
               /\ m.prevVal = v
               /\ \A mm \in prior : m.prevBal >= mm.prevBal

HiddenSafeAt(b, v) ==
    \E Q \in Quorum : HiddenSafeForQuorum(Q, b, v)

HiddenChosenAt(b, v) ==
    \E Q \in Quorum :
      \A a \in Q :
        [acc |-> a, bal |-> b, val |-> v] \in accepted

HiddenChosen(v) ==
    \E b \in HiddenBallot : HiddenChosenAt(b, v)

HiddenChosenValues == {v \in Value : HiddenChosen(v)}

HiddenMediumBound ==
    /\ Cardinality(acceptReq) <= 1
    /\ Cardinality(accepted) <= Cardinality(Acceptor)

HiddenSafety ==
    /\ Acceptor # {}
    /\ Value # {}
    /\ MaxBallot \in Nat
    /\ None \notin Value
    /\ HiddenQuorumAssumption
    /\ maxPromised \in [Acceptor -> {-1} \cup HiddenBallot]
    /\ acceptedBallot \in [Acceptor -> {-1} \cup HiddenBallot]
    /\ acceptedValue \in [Acceptor -> Value \cup {None}]
    /\ prepareReq \subseteq HiddenBallot
    /\ promises \subseteq HiddenPromiseRecord
    /\ acceptReq \subseteq HiddenProposalRecord
    /\ accepted \subseteq HiddenAcceptedRecord
    /\ learned \subseteq Value
    /\ Cardinality(HiddenChosenValues) <= 1
    /\ learned \subseteq HiddenChosenValues
    /\ \A a \in Acceptor :
         /\ acceptedBallot[a] <= maxPromised[a]
         /\ (acceptedBallot[a] = -1) = (acceptedValue[a] = None)
         /\ acceptedBallot[a] >= 0 =>
              [acc |-> a, bal |-> acceptedBallot[a],
               val |-> acceptedValue[a]] \in accepted
    /\ \A m \in promises :
         /\ m.bal <= maxPromised[m.acc]
         /\ (m.prevBal = -1) = (m.prevVal = None)
         /\ m.prevBal >= 0 =>
              [acc |-> m.acc, bal |-> m.prevBal,
               val |-> m.prevVal] \in accepted
    /\ \A p \in acceptReq : HiddenSafeAt(p.bal, p.val)
    /\ \A m \in accepted :
         [bal |-> m.bal, val |-> m.val] \in acceptReq
    /\ \A b \in HiddenBallot :
         Cardinality({p \in acceptReq : p.bal = b}) <= 1

HiddenLiveness ==
    \A v \in Value : HiddenChosen(v) ~> (v \in learned)

TopPromises ==
    \E Q \in Quorum : HiddenHasPromiseFromEvery(Q, MaxBallot)

TopProposed ==
    \E p \in acceptReq : p.bal = MaxBallot

TopChosen ==
    \E v \in Value : HiddenChosenAt(MaxBallot, v)

TopPrepareEventually == <>(MaxBallot \in prepareReq)

TopPrepareProgress ==
    (MaxBallot \in prepareReq) ~> TopPromises

TopProposalProgress ==
    TopPromises ~> TopProposed

TopAcceptanceProgress ==
    TopProposed ~> TopChosen

HiddenRequiredFairness ==
    /\ \A b \in HiddenBallot : WF_Obs(Phase1a(b))
    /\ \A a \in Acceptor : WF_Obs(Phase1b(a))
    /\ \A b \in HiddenBallot : WF_Obs(Phase2a(b))
    /\ \A a \in Acceptor : WF_Obs(Phase2b(a))
    /\ \A v \in Value : WF_Obs(Learn(v))

NoFairSpec == Init /\ [][Next]_Obs

NoPromiseFairness ==
    /\ \A b \in HiddenBallot : WF_Obs(Phase1a(b))
    /\ \A b \in HiddenBallot : WF_Obs(Phase2a(b))
    /\ \A a \in Acceptor : WF_Obs(Phase2b(a))
    /\ \A v \in Value : WF_Obs(Learn(v))

NoPromiseFairSpec == Init /\ [][Next]_Obs /\ NoPromiseFairness

NoProposalFairness ==
    /\ \A b \in HiddenBallot : WF_Obs(Phase1a(b))
    /\ \A a \in Acceptor : WF_Obs(Phase1b(a))
    /\ \A a \in Acceptor : WF_Obs(Phase2b(a))
    /\ \A v \in Value : WF_Obs(Learn(v))

NoProposalFairSpec == Init /\ [][Next]_Obs /\ NoProposalFairness

NoAcceptFairness ==
    /\ \A b \in HiddenBallot : WF_Obs(Phase1a(b))
    /\ \A a \in Acceptor : WF_Obs(Phase1b(a))
    /\ \A b \in HiddenBallot : WF_Obs(Phase2a(b))
    /\ \A v \in Value : WF_Obs(Learn(v))

NoAcceptFairSpec == Init /\ [][Next]_Obs /\ NoAcceptFairness

NoLearnFairness ==
    /\ \A b \in HiddenBallot : WF_Obs(Phase1a(b))
    /\ \A a \in Acceptor : WF_Obs(Phase1b(a))
    /\ \A b \in HiddenBallot : WF_Obs(Phase2a(b))
    /\ \A a \in Acceptor : WF_Obs(Phase2b(a))

NoLearnFairSpec == Init /\ [][Next]_Obs /\ NoLearnFairness

NoPrepare == prepareReq = {}
NoPromise == promises = {}
NoProposal == acceptReq = {}
NoAccepted == accepted = {}
NoChosen == HiddenChosenValues = {}
NoLearned == learned = {}
NoCarriedProposal ==
    \A p \in acceptReq : p.bal = 0

=============================================================================
