-------------------------------- MODULE Check --------------------------------
EXTENDS Solution

Obs == <<proposed, prepareReq, maxPromised, promises,
         acceptReq, votes, learned>>

HiddenBallot == 0..MaxBallot
HiddenPromiseRecord ==
    [acc : Acceptor, bal : HiddenBallot,
     prevBal : {-1} \cup HiddenBallot, prevVal : Value \cup {None}]
HiddenRequestRecord == [bal : HiddenBallot, val : Value]
HiddenVoteRecord == [acc : Acceptor, bal : HiddenBallot, val : Value]

HiddenCrossIntersection ==
    /\ Phase1Quorum # {}
    /\ Phase2Quorum # {}
    /\ \A Q \in Phase1Quorum : Q \subseteq Acceptor
    /\ \A R \in Phase2Quorum : R \subseteq Acceptor
    /\ \A Q \in Phase1Quorum, R \in Phase2Quorum : Q \cap R # {}

HiddenBallotPromises(Q, b) ==
    {m \in promises : m.acc \in Q /\ m.bal = b}

HiddenCompletePromises(Q, b) ==
    /\ Q \in Phase1Quorum
    /\ \A a \in Q :
         \E m \in HiddenBallotPromises(Q, b) : m.acc = a

RECURSIVE HiddenMax(_)
HiddenMax(xs) ==
    IF xs = {} THEN -1
    ELSE CHOOSE x \in xs : \A y \in xs : y <= x

HiddenHighest(Q, b) ==
    HiddenMax({m.prevBal : m \in HiddenBallotPromises(Q, b)})

HiddenSafeFor(Q, b, v) ==
    /\ HiddenCompletePromises(Q, b)
    /\ v \in proposed
    /\ LET h == HiddenHighest(Q, b)
       IN \/ h = -1
          \/ \E m \in HiddenBallotPromises(Q, b) :
               m.prevBal = h /\ m.prevVal = v

HiddenSafeAt(b, v) ==
    \E Q \in Phase1Quorum : HiddenSafeFor(Q, b, v)

HiddenChosenAt(b, v) ==
    \E Q \in Phase2Quorum :
      \A a \in Q :
        [acc |-> a, bal |-> b, val |-> v] \in votes

HiddenChosen(v) == \E b \in HiddenBallot : HiddenChosenAt(b, v)
HiddenChosenValues == {v \in Value : HiddenChosen(v)}

HiddenSafety ==
    /\ Acceptor # {}
    /\ Value # {}
    /\ MaxBallot \in Nat
    /\ None \notin Value
    /\ HiddenCrossIntersection
    /\ proposed \subseteq Value
    /\ prepareReq \subseteq HiddenBallot
    /\ maxPromised \in [Acceptor -> {-1} \cup HiddenBallot]
    /\ promises \subseteq HiddenPromiseRecord
    /\ acceptReq \subseteq HiddenRequestRecord
    /\ votes \subseteq HiddenVoteRecord
    /\ learned \subseteq Value
    /\ Cardinality(HiddenChosenValues) <= 1
    /\ learned \subseteq HiddenChosenValues
    /\ \A p \in acceptReq : HiddenSafeAt(p.bal, p.val)
    /\ \A m \in promises :
         /\ m.prevBal < m.bal
         /\ (m.prevBal = -1) = (m.prevVal = None)
         /\ m.prevBal >= 0 =>
              [acc |-> m.acc, bal |-> m.prevBal, val |-> m.prevVal] \in votes
    /\ \A m \in votes :
         [bal |-> m.bal, val |-> m.val] \in acceptReq
    /\ \A a \in Acceptor, b \in HiddenBallot :
         Cardinality({m \in votes : m.acc = a /\ m.bal = b}) <= 1
    /\ \A b \in HiddenBallot :
         Cardinality({p \in acceptReq : p.bal = b}) <= 1

HiddenLiveness ==
    \A v \in Value : HiddenChosen(v) ~> (v \in learned)

HiddenRequiredFairness ==
    /\ \A v \in Value : WF_Obs(Propose(v)) /\ WF_Obs(Learn(v))
    /\ \A b \in HiddenBallot :
         WF_Obs(Prepare(b)) /\ WF_Obs(AcceptRequest(b))
    /\ \A a \in Acceptor, b \in HiddenBallot :
         WF_Obs(Promise(a, b)) /\ WF_Obs(Accept(a, b))

TopPrepared == MaxBallot \in prepareReq
TopPromised ==
    \E Q \in Phase1Quorum : HiddenCompletePromises(Q, MaxBallot)
TopRequested == \E p \in acceptReq : p.bal = MaxBallot
TopChosen == \E v \in Value : HiddenChosenAt(MaxBallot, v)

PrepareProgress == <>TopPrepared
PromiseProgress == TopPrepared ~> TopPromised
RequestProgress == (TopPromised /\ proposed # {}) ~> TopRequested
AcceptProgress == TopRequested ~> TopChosen

NoFairSpec == Init /\ [][Next]_Obs

NoPromiseFairness ==
    /\ \A v \in Value : WF_Obs(Propose(v)) /\ WF_Obs(Learn(v))
    /\ \A b \in HiddenBallot :
         WF_Obs(Prepare(b)) /\ WF_Obs(AcceptRequest(b))
    /\ \A a \in Acceptor, b \in HiddenBallot : WF_Obs(Accept(a, b))
NoPromiseFairSpec == Init /\ [][Next]_Obs /\ NoPromiseFairness

NoRequestFairness ==
    /\ \A v \in Value : WF_Obs(Propose(v)) /\ WF_Obs(Learn(v))
    /\ \A b \in HiddenBallot : WF_Obs(Prepare(b))
    /\ \A a \in Acceptor, b \in HiddenBallot :
         WF_Obs(Promise(a, b)) /\ WF_Obs(Accept(a, b))
NoRequestFairSpec == Init /\ [][Next]_Obs /\ NoRequestFairness

NoAcceptFairness ==
    /\ \A v \in Value : WF_Obs(Propose(v)) /\ WF_Obs(Learn(v))
    /\ \A b \in HiddenBallot :
         WF_Obs(Prepare(b)) /\ WF_Obs(AcceptRequest(b))
    /\ \A a \in Acceptor, b \in HiddenBallot : WF_Obs(Promise(a, b))
NoAcceptFairSpec == Init /\ [][Next]_Obs /\ NoAcceptFairness

NoLearnFairness ==
    /\ \A v \in Value : WF_Obs(Propose(v))
    /\ \A b \in HiddenBallot :
         WF_Obs(Prepare(b)) /\ WF_Obs(AcceptRequest(b))
    /\ \A a \in Acceptor, b \in HiddenBallot :
         WF_Obs(Promise(a, b)) /\ WF_Obs(Accept(a, b))
NoLearnFairSpec == Init /\ [][Next]_Obs /\ NoLearnFairness

NoProposed == proposed = {}
NoPrepare == prepareReq = {}
NoPromises == promises = {}
NoRequests == acceptReq = {}
NoVotes == votes = {}
NoChosen == HiddenChosenValues = {}
NoLearned == learned = {}
NoRecovery ==
    \A p \in acceptReq : p.bal = 0

=============================================================================
