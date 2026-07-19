------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, TLC

CONSTANTS Acceptor, Value, Quorum, MaxBallot, None

Ballot == 0..MaxBallot
MaybeValue == Value \cup {None}
PromiseRecord ==
    [acc : Acceptor, bal : Ballot,
     prevBal : {-1} \cup Ballot, prevVal : MaybeValue]
ProposalRecord == [bal : Ballot, val : Value]
AcceptedRecord == [acc : Acceptor, bal : Ballot, val : Value]

VARIABLES maxPromised, acceptedBallot, acceptedValue,
          prepareReq, promises, acceptReq, accepted, learned

vars == <<maxPromised, acceptedBallot, acceptedValue,
          prepareReq, promises, acceptReq, accepted, learned>>

QuorumAssumption ==
    /\ Quorum # {}
    /\ \A Q \in Quorum : Q \subseteq Acceptor
    /\ \A Q1, Q2 \in Quorum : Q1 \cap Q2 # {}

Assumptions ==
    /\ Acceptor # {}
    /\ Value # {}
    /\ MaxBallot \in Nat
    /\ None \notin Value
    /\ QuorumAssumption

TypeOK ==
    /\ Assumptions
    /\ maxPromised \in [Acceptor -> {-1} \cup Ballot]
    /\ acceptedBallot \in [Acceptor -> {-1} \cup Ballot]
    /\ acceptedValue \in [Acceptor -> MaybeValue]
    /\ prepareReq \subseteq Ballot
    /\ promises \subseteq PromiseRecord
    /\ acceptReq \subseteq ProposalRecord
    /\ accepted \subseteq AcceptedRecord
    /\ learned \subseteq Value
    /\ \A a \in Acceptor :
         /\ acceptedBallot[a] <= maxPromised[a]
         /\ (acceptedBallot[a] = -1) = (acceptedValue[a] = None)

Init ==
    /\ maxPromised = [a \in Acceptor |-> -1]
    /\ acceptedBallot = [a \in Acceptor |-> -1]
    /\ acceptedValue = [a \in Acceptor |-> None]
    /\ prepareReq = {}
    /\ promises = {}
    /\ acceptReq = {}
    /\ accepted = {}
    /\ learned = {}

BallotPromises(Q, b) ==
    {m \in promises : m.acc \in Q /\ m.bal = b}

HasPromiseFromEvery(Q, b) ==
    \A a \in Q : \E m \in BallotPromises(Q, b) : m.acc = a

ReportedVotes(Q, b) ==
    {m \in BallotPromises(Q, b) : m.prevBal >= 0}

SafeForQuorum(Q, b, v) ==
    /\ Q \in Quorum
    /\ HasPromiseFromEvery(Q, b)
    /\ LET prior == ReportedVotes(Q, b)
       IN \/ prior = {}
          \/ \E m \in prior :
               /\ m.prevVal = v
               /\ \A mm \in prior : m.prevBal >= mm.prevBal

SafeAt(b, v) ==
    \E Q \in Quorum : SafeForQuorum(Q, b, v)

ChosenAt(b, v) ==
    \E Q \in Quorum :
      \A a \in Q :
        [acc |-> a, bal |-> b, val |-> v] \in accepted

Chosen(v) == \E b \in Ballot : ChosenAt(b, v)
ChosenValues == {v \in Value : Chosen(v)}

Phase1a(b) ==
    /\ b \in Ballot
    /\ b \notin prepareReq
    /\ prepareReq' = prepareReq \cup {b}
    /\ UNCHANGED <<maxPromised, acceptedBallot, acceptedValue,
                   promises, acceptReq, accepted, learned>>

Phase1b(a) ==
    /\ a \in Acceptor
    /\ \E b \in prepareReq :
         /\ b > maxPromised[a]
         /\ maxPromised' = [maxPromised EXCEPT ![a] = b]
         /\ promises' =
              promises \cup
                {[acc |-> a, bal |-> b,
                  prevBal |-> acceptedBallot[a],
                  prevVal |-> acceptedValue[a]]}
    /\ UNCHANGED <<acceptedBallot, acceptedValue, prepareReq,
                   acceptReq, accepted, learned>>

Phase2a(b) ==
    /\ b \in Ballot
    /\ ~ \E p \in acceptReq : p.bal = b
    /\ \E v \in Value :
         /\ SafeAt(b, v)
         /\ acceptReq' = acceptReq \cup {[bal |-> b, val |-> v]}
    /\ UNCHANGED <<maxPromised, acceptedBallot, acceptedValue,
                   prepareReq, promises, accepted, learned>>

Phase2b(a) ==
    /\ a \in Acceptor
    /\ \E p \in acceptReq :
         /\ p.bal >= maxPromised[a]
         /\ maxPromised' = [maxPromised EXCEPT ![a] = p.bal]
         /\ acceptedBallot' = [acceptedBallot EXCEPT ![a] = p.bal]
         /\ acceptedValue' = [acceptedValue EXCEPT ![a] = p.val]
         /\ accepted' =
              accepted \cup
                {[acc |-> a, bal |-> p.bal, val |-> p.val]}
    /\ UNCHANGED <<prepareReq, promises, acceptReq, learned>>

Learn(v) ==
    /\ v \in Value
    /\ v \notin learned
    /\ Chosen(v)
    /\ learned' = learned \cup {v}
    /\ UNCHANGED <<maxPromised, acceptedBallot, acceptedValue,
                   prepareReq, promises, acceptReq, accepted>>

Next ==
    \/ \E b \in Ballot : Phase1a(b) \/ Phase2a(b)
    \/ \E a \in Acceptor : Phase1b(a) \/ Phase2b(a)
    \/ \E v \in Value : Learn(v)

Fairness ==
    /\ \A b \in Ballot : WF_vars(Phase1a(b))
    /\ \A a \in Acceptor : WF_vars(Phase1b(a))
    /\ \A b \in Ballot : WF_vars(Phase2a(b))
    /\ \A a \in Acceptor : WF_vars(Phase2b(a))
    /\ \A v \in Value : WF_vars(Learn(v))

Spec == Init /\ [][Next]_vars /\ Fairness

Safety ==
    /\ TypeOK
    /\ Cardinality(ChosenValues) <= 1
    /\ learned \subseteq ChosenValues
    /\ \A p \in acceptReq : SafeAt(p.bal, p.val)
    /\ \A m \in accepted :
         [bal |-> m.bal, val |-> m.val] \in acceptReq

Liveness == \A v \in Value : Chosen(v) ~> (v \in learned)

StateConstraint ==
    /\ \A a \in Acceptor :
         maxPromised[a] \in {-1} \cup Ballot /\
         acceptedBallot[a] \in {-1} \cup Ballot
    /\ \A m \in promises : m.bal \in Ballot /\ m.prevBal \in {-1} \cup Ballot
    /\ \A p \in acceptReq : p.bal \in Ballot
    /\ \A m \in accepted : m.bal \in Ballot

=============================================================================
