-------------------------------- MODULE Check -------------------------------
EXTENDS Solution

Obs == <<proposed, fastStarted, prepareReq, maxPromised,
         votes, promises, classicReq, learned>>

HiddenBallot == 0..MaxBallot
HiddenClassicBallot == HiddenBallot \ FastBallot
HiddenVoteRecord == [acc : Acceptor, bal : HiddenBallot, val : Value]
HiddenPromiseRecord ==
    [acc : Acceptor, bal : HiddenClassicBallot,
     prevBal : {-1} \cup HiddenBallot, prevVal : Value \cup {None}]
HiddenClassicRequestRecord == [bal : HiddenClassicBallot, val : Value]

HiddenQuorumAssumption ==
    /\ ClassicQuorum # {}
    /\ FastQuorum # {}
    /\ \A Q \in ClassicQuorum \cup FastQuorum : Q \subseteq Acceptor
    /\ \A Q \in ClassicQuorum, R \in ClassicQuorum : Q \cap R # {}
    /\ \A Q \in ClassicQuorum, R \in FastQuorum : Q \cap R # {}
    /\ \A Q \in ClassicQuorum, R, S \in FastQuorum :
         Q \cap R \cap S # {}
    /\ \A Q, R, S \in FastQuorum : Q \cap R \cap S # {}

HiddenBallotPromises(Q, b) ==
    {m \in promises : m.acc \in Q /\ m.bal = b}

RECURSIVE HiddenSetMax(_)
HiddenSetMax(xs) ==
    IF xs = {} THEN -1
    ELSE CHOOSE x \in xs : \A y \in xs : y <= x

HiddenCompletePromises(Q, b) ==
    /\ Q \in ClassicQuorum
    /\ \A a \in Q :
         \E m \in HiddenBallotPromises(Q, b) : m.acc = a

HiddenHighestReported(Q, b) ==
    HiddenSetMax({m.prevBal : m \in HiddenBallotPromises(Q, b)})

HiddenPotentialFastValues(Q, b, h) ==
    {v \in Value :
       \E R \in FastQuorum :
         \A a \in Q \cap R :
           \E m \in HiddenBallotPromises(Q, b) :
             m.acc = a /\ m.prevBal = h /\ m.prevVal = v}

HiddenRecoveryCandidates(Q, b) ==
    LET h == HiddenHighestReported(Q, b)
    IN IF h = -1
       THEN {}
       ELSE IF h \in HiddenClassicBallot
            THEN {v \in Value :
                    \E m \in HiddenBallotPromises(Q, b) :
                      m.prevBal = h /\ m.prevVal = v}
            ELSE HiddenPotentialFastValues(Q, b, h)

HiddenSafeForRecovery(Q, b, v) ==
    /\ HiddenCompletePromises(Q, b)
    /\ v \in proposed
    /\ LET candidates == HiddenRecoveryCandidates(Q, b)
       IN IF candidates = {} THEN TRUE ELSE v \in candidates

HiddenSafeAt(b, v) ==
    \E Q \in ClassicQuorum : HiddenSafeForRecovery(Q, b, v)

HiddenChosenAt(b, v) ==
    IF b \in FastBallot
    THEN \E Q \in FastQuorum :
           \A a \in Q :
             [acc |-> a, bal |-> b, val |-> v] \in votes
    ELSE \E Q \in ClassicQuorum :
           \A a \in Q :
             [acc |-> a, bal |-> b, val |-> v] \in votes

HiddenChosen(v) == \E b \in HiddenBallot : HiddenChosenAt(b, v)
HiddenChosenValues == {v \in Value : HiddenChosen(v)}

HiddenSafety ==
    /\ Acceptor # {}
    /\ Value # {}
    /\ MaxBallot \in Nat
    /\ None \notin Value
    /\ FastBallot = {0}
    /\ HiddenClassicBallot # {}
    /\ HiddenQuorumAssumption
    /\ proposed \subseteq Value
    /\ fastStarted \subseteq FastBallot
    /\ prepareReq \subseteq HiddenClassicBallot
    /\ maxPromised \in [Acceptor -> {-1} \cup HiddenBallot]
    /\ votes \subseteq HiddenVoteRecord
    /\ promises \subseteq HiddenPromiseRecord
    /\ classicReq \subseteq HiddenClassicRequestRecord
    /\ learned \subseteq Value
    /\ Cardinality(HiddenChosenValues) <= 1
    /\ learned \subseteq HiddenChosenValues
    /\ \A p \in classicReq : HiddenSafeAt(p.bal, p.val)
    /\ \A m \in votes :
         /\ m.bal <= maxPromised[m.acc]
         /\ IF m.bal \in FastBallot
            THEN m.bal \in fastStarted /\ m.val \in proposed
            ELSE [bal |-> m.bal, val |-> m.val] \in classicReq
    /\ \A m \in promises :
         /\ m.bal <= maxPromised[m.acc]
         /\ (m.prevBal = -1) = (m.prevVal = None)
         /\ m.prevBal >= 0 =>
              [acc |-> m.acc, bal |-> m.prevBal, val |-> m.prevVal]
                \in votes
    /\ \A a \in Acceptor, b \in HiddenBallot :
         Cardinality({m \in votes : m.acc = a /\ m.bal = b}) <= 1
    /\ \A b \in HiddenClassicBallot :
         Cardinality({p \in classicReq : p.bal = b}) <= 1

HiddenLiveness ==
    \A v \in Value : HiddenChosen(v) ~> (v \in learned)

NoFairSpec == Init /\ [][Next]_Obs

NoPromiseFairness ==
    /\ \A v \in Value : WF_Obs(Submit(v)) /\ WF_Obs(Learn(v))
    /\ \A b \in FastBallot : WF_Obs(StartFast(b))
    /\ \A a \in Acceptor, b \in FastBallot, v \in Value :
         WF_Obs(FastVote(a, b, v))
    /\ \A b \in HiddenClassicBallot :
         WF_Obs(Prepare(b)) /\ WF_Obs(Recover(b))
    /\ \A a \in Acceptor, b \in HiddenClassicBallot :
         WF_Obs(ClassicVote(a, b))
NoPromiseFairSpec == Init /\ [][Next]_Obs /\ NoPromiseFairness

NoRecoverFairness ==
    /\ \A v \in Value : WF_Obs(Submit(v)) /\ WF_Obs(Learn(v))
    /\ \A b \in FastBallot : WF_Obs(StartFast(b))
    /\ \A a \in Acceptor, b \in FastBallot, v \in Value :
         WF_Obs(FastVote(a, b, v))
    /\ \A b \in HiddenClassicBallot : WF_Obs(Prepare(b))
    /\ \A a \in Acceptor, b \in HiddenClassicBallot :
         WF_Obs(Promise(a, b)) /\ WF_Obs(ClassicVote(a, b))
NoRecoverFairSpec == Init /\ [][Next]_Obs /\ NoRecoverFairness

NoClassicVoteFairness ==
    /\ \A v \in Value : WF_Obs(Submit(v)) /\ WF_Obs(Learn(v))
    /\ \A b \in FastBallot : WF_Obs(StartFast(b))
    /\ \A a \in Acceptor, b \in FastBallot, v \in Value :
         WF_Obs(FastVote(a, b, v))
    /\ \A b \in HiddenClassicBallot :
         WF_Obs(Prepare(b)) /\ WF_Obs(Recover(b))
    /\ \A a \in Acceptor, b \in HiddenClassicBallot :
         WF_Obs(Promise(a, b))
NoClassicVoteFairSpec == Init /\ [][Next]_Obs /\ NoClassicVoteFairness

NoLearnFairness ==
    /\ \A v \in Value : WF_Obs(Submit(v))
    /\ \A b \in FastBallot : WF_Obs(StartFast(b))
    /\ \A a \in Acceptor, b \in FastBallot, v \in Value :
         WF_Obs(FastVote(a, b, v))
    /\ \A b \in HiddenClassicBallot :
         WF_Obs(Prepare(b)) /\ WF_Obs(Recover(b))
    /\ \A a \in Acceptor, b \in HiddenClassicBallot :
         WF_Obs(Promise(a, b)) /\ WF_Obs(ClassicVote(a, b))
NoLearnFairSpec == Init /\ [][Next]_Obs /\ NoLearnFairness

TopPrepared == MaxBallot \in prepareReq
TopPromised ==
    \E Q \in ClassicQuorum : HiddenCompletePromises(Q, MaxBallot)
TopRecovered == \E p \in classicReq : p.bal = MaxBallot
TopChosen == \E v \in Value : HiddenChosenAt(MaxBallot, v)

PrepareEventually == <>TopPrepared
PromiseProgress == TopPrepared ~> TopPromised
RecoveryProgress == TopPromised ~> TopRecovered
ClassicVoteProgress == TopRecovered ~> TopChosen

HiddenRequiredFairness ==
    /\ \A v \in Value : WF_Obs(Submit(v)) /\ WF_Obs(Learn(v))
    /\ \A b \in FastBallot : WF_Obs(StartFast(b))
    /\ \A a \in Acceptor, b \in FastBallot, v \in Value :
         WF_Obs(FastVote(a, b, v))
    /\ \A b \in HiddenClassicBallot :
         WF_Obs(Prepare(b)) /\ WF_Obs(Recover(b))
    /\ \A a \in Acceptor, b \in HiddenClassicBallot :
         WF_Obs(Promise(a, b)) /\ WF_Obs(ClassicVote(a, b))

NoSubmit == proposed = {}
NoFastStart == fastStarted = {}
NoFastVote == \A m \in votes : m.bal \notin FastBallot
NoCollision ==
    \A b \in FastBallot :
      Cardinality({v \in Value :
        \E m \in votes : m.bal = b /\ m.val = v}) <= 1
NoPrepare == prepareReq = {}
NoPromise == promises = {}
NoRecovery == classicReq = {}
NoClassicVote == \A m \in votes : m.bal \in FastBallot
NoChosen == HiddenChosenValues = {}
NoLearn == learned = {}
NoForcedRecovery ==
    \A p \in classicReq :
      \A Q \in ClassicQuorum :
        HiddenCompletePromises(Q, p.bal) =>
          HiddenRecoveryCandidates(Q, p.bal) = {}
NoFreeRecovery ==
    \A p \in classicReq :
      \A Q \in ClassicQuorum :
        HiddenCompletePromises(Q, p.bal) =>
          HiddenRecoveryCandidates(Q, p.bal) # {}

=============================================================================
