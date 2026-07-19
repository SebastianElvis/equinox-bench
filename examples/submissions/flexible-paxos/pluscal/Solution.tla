------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, TLC

CONSTANTS Acceptor, Value, Phase1Quorum, Phase2Quorum, MaxBallot, None

Ballot == 0..MaxBallot
MaybeBallot == {-1} \cup Ballot
MaybeValue == Value \cup {None}
PromiseRecord ==
    [acc : Acceptor, bal : Ballot,
     prevBal : MaybeBallot, prevVal : MaybeValue]
RequestRecord == [bal : Ballot, val : Value]
VoteRecord == [acc : Acceptor, bal : Ballot, val : Value]

(* --algorithm FlexiblePaxos {
variables
  proposed = {},
  prepareReq = {},
  maxPromised = [a \in Acceptor |-> -1],
  promises = {},
  acceptReq = {},
  votes = {},
  learned = {};

define {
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
      SetMax({m.prevBal : m \in BallotPromises(Q, b)})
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
}

fair process (Client \in {<<"client", v>> : v \in Value}) {
CPropose:
  await self[2] \notin proposed;
  proposed := proposed \cup {self[2]};
}

fair process (Coordinator \in {<<"coordinator", b>> : b \in Ballot}) {
CPrepare:
  await self[2] \notin prepareReq;
  prepareReq := prepareReq \cup {self[2]};
CRequest:
  await ~ \E p \in acceptReq : p.bal = self[2];
  with (v \in {x \in Value : SafeAt(self[2], x)}) {
    acceptReq := acceptReq \cup {[bal |-> self[2], val |-> v]};
  };
}

fair process (Promiser \in {<<"promiser", a>> : a \in Acceptor}) {
CPromise:
  with (b \in {x \in prepareReq : x > maxPromised[self[2]]}) {
    maxPromised[self[2]] := b;
    promises := promises \cup
      {[acc |-> self[2], bal |-> b,
        prevBal |-> PriorBallot(self[2]),
        prevVal |-> PriorValue(self[2])]};
  };
  goto CPromise;
}

fair process (Voter \in {<<"voter", a>> : a \in Acceptor}) {
CAccept:
  with (p \in {x \in acceptReq :
                x.bal >= maxPromised[self[2]]
                /\ ~ \E m \in votes :
                     m.acc = self[2] /\ m.bal = x.bal}) {
    maxPromised[self[2]] := p.bal;
    votes := votes \cup
      {[acc |-> self[2], bal |-> p.bal, val |-> p.val]};
  };
  goto CAccept;
}

fair process (Learner \in {<<"learner", v>> : v \in Value}) {
CLearn:
  await self[2] \notin learned /\ Chosen(self[2]);
  learned := learned \cup {self[2]};
}
} *)

\* BEGIN TRANSLATION
VARIABLES proposed, prepareReq, maxPromised, promises, acceptReq, votes, 
          learned, pc

(* define statement *)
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
    SetMax({m.prevBal : m \in BallotPromises(Q, b)})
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


vars == << proposed, prepareReq, maxPromised, promises, acceptReq, votes, 
           learned, pc >>

ProcSet == ({<<"client", v>> : v \in Value}) \cup ({<<"coordinator", b>> : b \in Ballot}) \cup ({<<"promiser", a>> : a \in Acceptor}) \cup ({<<"voter", a>> : a \in Acceptor}) \cup ({<<"learner", v>> : v \in Value})

Init == (* Global variables *)
        /\ proposed = {}
        /\ prepareReq = {}
        /\ maxPromised = [a \in Acceptor |-> -1]
        /\ promises = {}
        /\ acceptReq = {}
        /\ votes = {}
        /\ learned = {}
        /\ pc = [self \in ProcSet |-> CASE self \in {<<"client", v>> : v \in Value} -> "CPropose"
                                        [] self \in {<<"coordinator", b>> : b \in Ballot} -> "CPrepare"
                                        [] self \in {<<"promiser", a>> : a \in Acceptor} -> "CPromise"
                                        [] self \in {<<"voter", a>> : a \in Acceptor} -> "CAccept"
                                        [] self \in {<<"learner", v>> : v \in Value} -> "CLearn"]

CPropose(self) == /\ pc[self] = "CPropose"
                  /\ self[2] \notin proposed
                  /\ proposed' = (proposed \cup {self[2]})
                  /\ pc' = [pc EXCEPT ![self] = "Done"]
                  /\ UNCHANGED << prepareReq, maxPromised, promises, acceptReq, 
                                  votes, learned >>

Client(self) == CPropose(self)

CPrepare(self) == /\ pc[self] = "CPrepare"
                  /\ self[2] \notin prepareReq
                  /\ prepareReq' = (prepareReq \cup {self[2]})
                  /\ pc' = [pc EXCEPT ![self] = "CRequest"]
                  /\ UNCHANGED << proposed, maxPromised, promises, acceptReq, 
                                  votes, learned >>

CRequest(self) == /\ pc[self] = "CRequest"
                  /\ ~ \E p \in acceptReq : p.bal = self[2]
                  /\ \E v \in {x \in Value : SafeAt(self[2], x)}:
                       acceptReq' = (acceptReq \cup {[bal |-> self[2], val |-> v]})
                  /\ pc' = [pc EXCEPT ![self] = "Done"]
                  /\ UNCHANGED << proposed, prepareReq, maxPromised, promises, 
                                  votes, learned >>

Coordinator(self) == CPrepare(self) \/ CRequest(self)

CPromise(self) == /\ pc[self] = "CPromise"
                  /\ \E b \in {x \in prepareReq : x > maxPromised[self[2]]}:
                       /\ maxPromised' = [maxPromised EXCEPT ![self[2]] = b]
                       /\ promises' = (          promises \cup
                                       {[acc |-> self[2], bal |-> b,
                                         prevBal |-> PriorBallot(self[2]),
                                         prevVal |-> PriorValue(self[2])]})
                  /\ pc' = [pc EXCEPT ![self] = "CPromise"]
                  /\ UNCHANGED << proposed, prepareReq, acceptReq, votes, 
                                  learned >>

Promiser(self) == CPromise(self)

CAccept(self) == /\ pc[self] = "CAccept"
                 /\ \E p \in {x \in acceptReq :
                               x.bal >= maxPromised[self[2]]
                               /\ ~ \E m \in votes :
                                    m.acc = self[2] /\ m.bal = x.bal}:
                      /\ maxPromised' = [maxPromised EXCEPT ![self[2]] = p.bal]
                      /\ votes' = (       votes \cup
                                   {[acc |-> self[2], bal |-> p.bal, val |-> p.val]})
                 /\ pc' = [pc EXCEPT ![self] = "CAccept"]
                 /\ UNCHANGED << proposed, prepareReq, promises, acceptReq, 
                                 learned >>

Voter(self) == CAccept(self)

CLearn(self) == /\ pc[self] = "CLearn"
                /\ self[2] \notin learned /\ Chosen(self[2])
                /\ learned' = (learned \cup {self[2]})
                /\ pc' = [pc EXCEPT ![self] = "Done"]
                /\ UNCHANGED << proposed, prepareReq, maxPromised, promises, 
                                acceptReq, votes >>

Learner(self) == CLearn(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == (\E self \in {<<"client", v>> : v \in Value}: Client(self))
           \/ (\E self \in {<<"coordinator", b>> : b \in Ballot}: Coordinator(self))
           \/ (\E self \in {<<"promiser", a>> : a \in Acceptor}: Promiser(self))
           \/ (\E self \in {<<"voter", a>> : a \in Acceptor}: Voter(self))
           \/ (\E self \in {<<"learner", v>> : v \in Value}: Learner(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"client", v>> : v \in Value} : WF_vars(Client(self))
        /\ \A self \in {<<"coordinator", b>> : b \in Ballot} : WF_vars(Coordinator(self))
        /\ \A self \in {<<"promiser", a>> : a \in Acceptor} : WF_vars(Promiser(self))
        /\ \A self \in {<<"voter", a>> : a \in Acceptor} : WF_vars(Voter(self))
        /\ \A self \in {<<"learner", v>> : v \in Value} : WF_vars(Learner(self))

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION

Propose(v) ==
    /\ v \in Value
    /\ CPropose(<<"client", v>>)
    /\ proposed' = proposed \cup {v}

Prepare(b) ==
    /\ b \in Ballot
    /\ CPrepare(<<"coordinator", b>>)
    /\ prepareReq' = prepareReq \cup {b}

Promise(a, b) ==
    /\ a \in Acceptor
    /\ b \in Ballot
    /\ CPromise(<<"promiser", a>>)
    /\ \E m \in promises' \ promises : m.acc = a /\ m.bal = b

AcceptRequest(b) ==
    /\ b \in Ballot
    /\ CRequest(<<"coordinator", b>>)
    /\ \E p \in acceptReq' \ acceptReq : p.bal = b

Accept(a, b) ==
    /\ a \in Acceptor
    /\ b \in Ballot
    /\ CAccept(<<"voter", a>>)
    /\ \E m \in votes' \ votes : m.acc = a /\ m.bal = b

Learn(v) ==
    /\ v \in Value
    /\ CLearn(<<"learner", v>>)
    /\ learned' = learned \cup {v}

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
    /\ maxPromised \in [Acceptor -> MaybeBallot]
    /\ promises \subseteq PromiseRecord
    /\ acceptReq \subseteq RequestRecord
    /\ votes \subseteq VoteRecord
    /\ learned \subseteq Value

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
