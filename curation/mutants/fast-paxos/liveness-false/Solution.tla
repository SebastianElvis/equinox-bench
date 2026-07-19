------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, TLC

CONSTANTS Acceptor, Value, ClassicQuorum, FastQuorum, FastBallot,
          MaxBallot, None

Ballot == 0..MaxBallot
ClassicBallot == Ballot \ FastBallot

VoteRecord == [acc : Acceptor, bal : Ballot, val : Value]
PromiseRecord ==
    [acc : Acceptor, bal : ClassicBallot,
     prevBal : {-1} \cup Ballot, prevVal : Value \cup {None}]
ClassicRequestRecord == [bal : ClassicBallot, val : Value]

VARIABLES proposed, fastStarted, prepareReq, maxPromised,
          votes, promises, classicReq, learned

vars == <<proposed, fastStarted, prepareReq, maxPromised,
          votes, promises, classicReq, learned>>

QuorumAssumption ==
    /\ ClassicQuorum # {}
    /\ FastQuorum # {}
    /\ \A Q \in ClassicQuorum \cup FastQuorum : Q \subseteq Acceptor
    /\ \A Q \in ClassicQuorum, R \in ClassicQuorum : Q \cap R # {}
    /\ \A Q \in ClassicQuorum, R \in FastQuorum : Q \cap R # {}
    /\ \A Q \in ClassicQuorum, R, S \in FastQuorum :
         Q \cap R \cap S # {}
    /\ \A Q, R, S \in FastQuorum : Q \cap R \cap S # {}

Assumptions ==
    /\ Acceptor # {}
    /\ Value # {}
    /\ MaxBallot \in Nat
    /\ None \notin Value
    /\ FastBallot = {0}
    /\ ClassicBallot # {}
    /\ QuorumAssumption

TypeOK ==
    /\ Assumptions
    /\ proposed \subseteq Value
    /\ fastStarted \subseteq FastBallot
    /\ prepareReq \subseteq ClassicBallot
    /\ maxPromised \in [Acceptor -> {-1} \cup Ballot]
    /\ votes \subseteq VoteRecord
    /\ promises \subseteq PromiseRecord
    /\ classicReq \subseteq ClassicRequestRecord
    /\ learned \subseteq Value

Init ==
    /\ proposed = {}
    /\ fastStarted = {}
    /\ prepareReq = {}
    /\ maxPromised = [a \in Acceptor |-> -1]
    /\ votes = {}
    /\ promises = {}
    /\ classicReq = {}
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
    /\ Q \in ClassicQuorum
    /\ \A a \in Q :
         \E m \in BallotPromises(Q, b) : m.acc = a

HighestReported(Q, b) ==
    SetMax({m.prevBal : m \in BallotPromises(Q, b)})

PotentialFastValues(Q, b, h) ==
    {v \in Value :
       \E R \in FastQuorum :
         \A a \in Q \cap R :
           \E m \in BallotPromises(Q, b) :
             m.acc = a /\ m.prevBal = h /\ m.prevVal = v}

RecoveryCandidates(Q, b) ==
    LET h == HighestReported(Q, b)
    IN IF h = -1
       THEN {}
       ELSE IF h \in ClassicBallot
            THEN {v \in Value :
                    \E m \in BallotPromises(Q, b) :
                      m.prevBal = h /\ m.prevVal = v}
            ELSE PotentialFastValues(Q, b, h)

SafeForRecovery(Q, b, v) ==
    /\ CompletePromises(Q, b)
    /\ v \in proposed
    /\ LET candidates == RecoveryCandidates(Q, b)
       IN IF candidates = {} THEN TRUE ELSE v \in candidates

SafeAt(b, v) ==
    \E Q \in ClassicQuorum : SafeForRecovery(Q, b, v)

ChosenAt(b, v) ==
    IF b \in FastBallot
    THEN \E Q \in FastQuorum :
           \A a \in Q : [acc |-> a, bal |-> b, val |-> v] \in votes
    ELSE \E Q \in ClassicQuorum :
           \A a \in Q : [acc |-> a, bal |-> b, val |-> v] \in votes

Chosen(v) == \E b \in Ballot : ChosenAt(b, v)
ChosenValues == {v \in Value : Chosen(v)}

Submit(v) ==
    /\ v \in Value
    /\ v \notin proposed
    /\ proposed' = proposed \cup {v}
    /\ UNCHANGED <<fastStarted, prepareReq, maxPromised,
                   votes, promises, classicReq, learned>>

StartFast(b) ==
    /\ b \in FastBallot
    /\ b \notin fastStarted
    /\ fastStarted' = fastStarted \cup {b}
    /\ UNCHANGED <<proposed, prepareReq, maxPromised,
                   votes, promises, classicReq, learned>>

FastVote(a, b, v) ==
    /\ a \in Acceptor
    /\ b \in fastStarted
    /\ v \in proposed
    /\ b >= maxPromised[a]
    /\ ~ \E m \in votes : m.acc = a /\ m.bal = b
    /\ maxPromised' = [maxPromised EXCEPT ![a] = b]
    /\ votes' = votes \cup {[acc |-> a, bal |-> b, val |-> v]}
    /\ UNCHANGED <<proposed, fastStarted, prepareReq,
                   promises, classicReq, learned>>

Prepare(b) ==
    /\ b \in ClassicBallot
    /\ b \notin prepareReq
    /\ prepareReq' = prepareReq \cup {b}
    /\ UNCHANGED <<proposed, fastStarted, maxPromised,
                   votes, promises, classicReq, learned>>

Promise(a, b) ==
    /\ a \in Acceptor
    /\ b \in prepareReq
    /\ b > maxPromised[a]
    /\ maxPromised' = [maxPromised EXCEPT ![a] = b]
    /\ promises' =
         promises \cup
           {[acc |-> a, bal |-> b,
             prevBal |-> PriorBallot(a), prevVal |-> PriorValue(a)]}
    /\ UNCHANGED <<proposed, fastStarted, prepareReq,
                   votes, classicReq, learned>>

Recover(b) ==
    /\ b \in ClassicBallot
    /\ ~ \E p \in classicReq : p.bal = b
    /\ \E v \in Value :
         /\ SafeAt(b, v)
         /\ classicReq' =
              classicReq \cup {[bal |-> b, val |-> v]}
    /\ UNCHANGED <<proposed, fastStarted, prepareReq, maxPromised,
                   votes, promises, learned>>

ClassicVote(a, b) ==
    /\ a \in Acceptor
    /\ b \in ClassicBallot
    /\ \E p \in classicReq :
         /\ p.bal = b
         /\ b >= maxPromised[a]
         /\ ~ \E m \in votes : m.acc = a /\ m.bal = b
         /\ maxPromised' = [maxPromised EXCEPT ![a] = b]
         /\ votes' =
              votes \cup {[acc |-> a, bal |-> b, val |-> p.val]}
    /\ UNCHANGED <<proposed, fastStarted, prepareReq,
                   promises, classicReq, learned>>

Learn(v) ==
    /\ v \in Value
    /\ v \notin learned
    /\ Chosen(v)
    /\ learned' = learned \cup {v}
    /\ UNCHANGED <<proposed, fastStarted, prepareReq, maxPromised,
                   votes, promises, classicReq>>

Next ==
    \/ \E v \in Value : Submit(v) \/ Learn(v)
    \/ \E b \in FastBallot : StartFast(b)
    \/ \E a \in Acceptor, b \in FastBallot, v \in Value :
         FastVote(a, b, v)
    \/ \E b \in ClassicBallot : Prepare(b) \/ Recover(b)
    \/ \E a \in Acceptor, b \in ClassicBallot :
         Promise(a, b) \/ ClassicVote(a, b)
    \/ UNCHANGED vars

Fairness ==
    /\ \A v \in Value : WF_vars(Submit(v)) /\ WF_vars(Learn(v))
    /\ \A b \in FastBallot : WF_vars(StartFast(b))
    /\ \A a \in Acceptor, b \in FastBallot, v \in Value :
         WF_vars(FastVote(a, b, v))
    /\ \A b \in ClassicBallot :
         WF_vars(Prepare(b)) /\ WF_vars(Recover(b))
    /\ \A a \in Acceptor, b \in ClassicBallot :
         WF_vars(Promise(a, b)) /\ WF_vars(ClassicVote(a, b))

Spec == Init /\ [][Next]_vars /\ Fairness

Safety ==
    /\ TypeOK
    /\ Cardinality(ChosenValues) <= 1
    /\ learned \subseteq ChosenValues
    /\ \A p \in classicReq : SafeAt(p.bal, p.val)
    /\ \A m \in votes :
         IF m.bal \in FastBallot
         THEN m.bal \in fastStarted /\ m.val \in proposed
         ELSE [bal |-> m.bal, val |-> m.val] \in classicReq
    /\ \A a \in Acceptor, b \in Ballot :
         Cardinality({m \in votes : m.acc = a /\ m.bal = b}) <= 1
    /\ \A b \in ClassicBallot :
         Cardinality({p \in classicReq : p.bal = b}) <= 1

ReferenceLiveness == \A v \in Value : Chosen(v) ~> (v \in learned)
Liveness == FALSE

StateConstraint ==
    /\ \A a \in Acceptor : maxPromised[a] \in {-1} \cup Ballot
    /\ \A m \in votes : m.bal \in Ballot
    /\ \A m \in promises :
         m.bal \in ClassicBallot /\ m.prevBal \in {-1} \cup Ballot

=============================================================================
