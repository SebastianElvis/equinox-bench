------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, TLC

CONSTANTS Acceptor, Value, Phase1Quorum, Phase2Quorum, MaxBallot, None

Ballot == 0..MaxBallot
PromiseRecord ==
    [acc : Acceptor, bal : Ballot,
     prevBal : {-1} \cup Ballot, prevVal : Value \cup {None}]
RequestRecord == [bal : Ballot, val : Value]
VoteRecord == [acc : Acceptor, bal : Ballot, val : Value]

VARIABLES proposed, prepareReq, maxPromised, promises,
          acceptReq, votes, learned

vars == <<proposed, prepareReq, maxPromised, promises,
          acceptReq, votes, learned>>

CrossIntersection ==
    /\ Phase1Quorum # {}
    /\ Phase2Quorum # {}
    /\ \A Q \in Phase1Quorum : Q \subseteq Acceptor
    /\ \A R \in Phase2Quorum : R \subseteq Acceptor
    /\ \A Q \in Phase1Quorum, R \in Phase2Quorum : Q \cap R # {}

Assumptions ==
    /\ Acceptor # {}
    /\ Value # {}
    /\ MaxBallot \in Nat
    /\ None \notin Value
    /\ CrossIntersection

TypeOK ==
    /\ Assumptions
    /\ proposed \subseteq Value
    /\ prepareReq \subseteq Ballot
    /\ maxPromised \in [Acceptor -> {-1} \cup Ballot]
    /\ promises \subseteq PromiseRecord
    /\ acceptReq \subseteq RequestRecord
    /\ votes \subseteq VoteRecord
    /\ learned \subseteq Value

Init ==
    /\ proposed = {}
    /\ prepareReq = {}
    /\ maxPromised = [a \in Acceptor |-> -1]
    /\ promises = {}
    /\ acceptReq = {}
    /\ votes = {}
    /\ learned = {}

RECURSIVE SetMax(_)
SetMax(xs) ==
    IF xs = {} THEN -1
    ELSE CHOOSE x \in xs : \A y \in xs : y <= x

VotesOf(a) == {m \in votes : m.acc = a}
PriorBallot(a) == SetMax({m.bal : m \in VotesOf(a)})
PriorValue(a) ==
    IF PriorBallot(a) = -1
    THEN None
    ELSE CHOOSE v \in Value :
           [acc |-> a, bal |-> PriorBallot(a), val |-> v] \in votes

BallotPromises(Q, b) ==
    {m \in promises : m.acc \in Q /\ m.bal = b}

CompletePromises(Q, b) ==
    /\ Q \in Phase1Quorum
    /\ \A a \in Q :
         \E m \in BallotPromises(Q, b) : m.acc = a

HighestReported(Q, b) ==
    IF BallotPromises(Q, b) = {} THEN -1
    ELSE CHOOSE h \in {m.prevBal : m \in BallotPromises(Q, b)} :
           \A x \in {m.prevBal : m \in BallotPromises(Q, b)} : h <= x

SafeForQuorum(Q, b, v) ==
    /\ CompletePromises(Q, b)
    /\ v \in proposed
    /\ LET h == HighestReported(Q, b)
       IN \/ h = -1
          \/ \E m \in BallotPromises(Q, b) :
               m.prevBal = h /\ m.prevVal = v

SafeAt(b, v) ==
    \E Q \in Phase1Quorum : SafeForQuorum(Q, b, v)

ChosenAt(b, v) ==
    \E Q \in Phase2Quorum :
      \A a \in Q :
        [acc |-> a, bal |-> b, val |-> v] \in votes

Chosen(v) == \E b \in Ballot : ChosenAt(b, v)
ChosenValues == {v \in Value : Chosen(v)}

Propose(v) ==
    /\ v \in Value
    /\ v \notin proposed
    /\ proposed' = proposed \cup {v}
    /\ UNCHANGED <<prepareReq, maxPromised, promises,
                   acceptReq, votes, learned>>

Prepare(b) ==
    /\ b \in Ballot
    /\ b \notin prepareReq
    /\ prepareReq' = prepareReq \cup {b}
    /\ UNCHANGED <<proposed, maxPromised, promises,
                   acceptReq, votes, learned>>

Promise(a, b) ==
    /\ a \in Acceptor
    /\ b \in prepareReq
    /\ b > maxPromised[a]
    /\ maxPromised' = [maxPromised EXCEPT ![a] = b]
    /\ promises' =
         promises \cup
           {[acc |-> a, bal |-> b,
             prevBal |-> PriorBallot(a), prevVal |-> PriorValue(a)]}
    /\ UNCHANGED <<proposed, prepareReq, acceptReq, votes, learned>>

AcceptRequest(b) ==
    /\ b \in Ballot
    /\ ~ \E p \in acceptReq : p.bal = b
    /\ \E v \in Value :
         /\ SafeAt(b, v)
         /\ acceptReq' = acceptReq \cup {[bal |-> b, val |-> v]}
    /\ UNCHANGED <<proposed, prepareReq, maxPromised,
                   promises, votes, learned>>

Accept(a, b) ==
    /\ a \in Acceptor
    /\ b \in Ballot
    /\ \E p \in acceptReq :
         /\ p.bal = b
         /\ b >= maxPromised[a]
         /\ ~ \E m \in votes : m.acc = a /\ m.bal = b
         /\ maxPromised' = [maxPromised EXCEPT ![a] = b]
         /\ votes' = votes \cup
              {[acc |-> a, bal |-> b, val |-> p.val]}
    /\ UNCHANGED <<proposed, prepareReq, promises, acceptReq, learned>>

Learn(v) ==
    /\ v \in Value
    /\ v \notin learned
    /\ Chosen(v)
    /\ learned' = learned \cup {v}
    /\ UNCHANGED <<proposed, prepareReq, maxPromised,
                   promises, acceptReq, votes>>

Next ==
    \/ \E v \in Value : Propose(v) \/ Learn(v)
    \/ \E b \in Ballot : Prepare(b) \/ AcceptRequest(b)
    \/ \E a \in Acceptor, b \in Ballot :
         Promise(a, b) \/ Accept(a, b)
    \/ UNCHANGED vars

Fairness ==
    /\ \A v \in Value : WF_vars(Propose(v)) /\ WF_vars(Learn(v))
    /\ \A b \in Ballot :
         WF_vars(Prepare(b)) /\ WF_vars(AcceptRequest(b))
    /\ \A a \in Acceptor, b \in Ballot :
         WF_vars(Promise(a, b)) /\ WF_vars(Accept(a, b))

Spec == Init /\ [][Next]_vars /\ Fairness

Safety ==
    /\ TypeOK
    /\ Cardinality(ChosenValues) <= 1
    /\ learned \subseteq ChosenValues
    /\ \A p \in acceptReq : SafeAt(p.bal, p.val)
    /\ \A m \in votes :
         [bal |-> m.bal, val |-> m.val] \in acceptReq
    /\ \A a \in Acceptor, b \in Ballot :
         Cardinality({m \in votes : m.acc = a /\ m.bal = b}) <= 1
    /\ \A b \in Ballot :
         Cardinality({p \in acceptReq : p.bal = b}) <= 1

Liveness == \A v \in Value : Chosen(v) ~> (v \in learned)

StateConstraint ==
    /\ \A a \in Acceptor : maxPromised[a] \in {-1} \cup Ballot
    /\ \A m \in votes : m.bal \in Ballot
    /\ \A m \in promises :
         m.bal \in Ballot /\ m.prevBal \in {-1} \cup Ballot

=============================================================================
