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

(* --algorithm Paxos {
variables
  maxPromised = [a \in Acceptor |-> -1],
  acceptedBallot = [a \in Acceptor |-> -1],
  acceptedValue = [a \in Acceptor |-> None],
  prepareReq = {},
  promises = {},
  acceptReq = {},
  accepted = {},
  learned = {};

define {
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
}

fair process (Prepare \in {<<"prepare", b>> : b \in Ballot}) {
P1a:
  await self[2] \notin prepareReq;
  prepareReq := prepareReq \cup {self[2]};
}

fair process (Promise \in {<<"promise", a>> : a \in Acceptor}) {
P1b:
  with (b \in {x \in prepareReq : x > maxPromised[self[2]]}) {
    maxPromised[self[2]] := b;
    promises := promises \cup
      {[acc |-> self[2], bal |-> b,
        prevBal |-> acceptedBallot[self[2]],
        prevVal |-> acceptedValue[self[2]]]};
  };
  goto P1b;
}

fair process (Propose \in {<<"propose", b>> : b \in Ballot}) {
P2a:
  await ~ \E p \in acceptReq : p.bal = self[2];
  with (v \in {x \in Value : SafeAt(self[2], x)}) {
    acceptReq := acceptReq \cup {[bal |-> self[2], val |-> v]};
  };
}

fair process (Accept \in {<<"accept", a>> : a \in Acceptor}) {
P2b:
  with (p \in {x \in acceptReq : x.bal >= maxPromised[self[2]]}) {
    maxPromised[self[2]] := p.bal;
    acceptedBallot[self[2]] := p.bal;
    acceptedValue[self[2]] := p.val;
    accepted := accepted \cup
      {[acc |-> self[2], bal |-> p.bal, val |-> p.val]};
  };
  goto P2b;
}

fair process (Learner \in {<<"learn", v>> : v \in Value}) {
LearnStep:
  await self[2] \notin learned /\ Chosen(self[2]);
  learned := learned \cup {self[2]};
}
} *)

\* BEGIN TRANSLATION
VARIABLES maxPromised, acceptedBallot, acceptedValue, prepareReq, promises, 
          acceptReq, accepted, learned, pc

(* define statement *)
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


vars == << maxPromised, acceptedBallot, acceptedValue, prepareReq, promises, 
           acceptReq, accepted, learned, pc >>

ProcSet == ({<<"prepare", b>> : b \in Ballot}) \cup ({<<"promise", a>> : a \in Acceptor}) \cup ({<<"propose", b>> : b \in Ballot}) \cup ({<<"accept", a>> : a \in Acceptor}) \cup ({<<"learn", v>> : v \in Value})

Init == (* Global variables *)
        /\ maxPromised = [a \in Acceptor |-> -1]
        /\ acceptedBallot = [a \in Acceptor |-> -1]
        /\ acceptedValue = [a \in Acceptor |-> None]
        /\ prepareReq = {}
        /\ promises = {}
        /\ acceptReq = {}
        /\ accepted = {}
        /\ learned = {}
        /\ pc = [self \in ProcSet |-> CASE self \in {<<"prepare", b>> : b \in Ballot} -> "P1a"
                                        [] self \in {<<"promise", a>> : a \in Acceptor} -> "P1b"
                                        [] self \in {<<"propose", b>> : b \in Ballot} -> "P2a"
                                        [] self \in {<<"accept", a>> : a \in Acceptor} -> "P2b"
                                        [] self \in {<<"learn", v>> : v \in Value} -> "LearnStep"]

P1a(self) == /\ pc[self] = "P1a"
             /\ self[2] \notin prepareReq
             /\ prepareReq' = (prepareReq \cup {self[2]})
             /\ pc' = [pc EXCEPT ![self] = "Done"]
             /\ UNCHANGED << maxPromised, acceptedBallot, acceptedValue, 
                             promises, acceptReq, accepted, learned >>

Prepare(self) == P1a(self)

P1b(self) == /\ pc[self] = "P1b"
             /\ \E b \in {x \in prepareReq : x > maxPromised[self[2]]}:
                  /\ maxPromised' = [maxPromised EXCEPT ![self[2]] = b]
                  /\ promises' = (          promises \cup
                                  {[acc |-> self[2], bal |-> b,
                                    prevBal |-> acceptedBallot[self[2]],
                                    prevVal |-> acceptedValue[self[2]]]})
             /\ pc' = [pc EXCEPT ![self] = "P1b"]
             /\ UNCHANGED << acceptedBallot, acceptedValue, prepareReq, 
                             acceptReq, accepted, learned >>

Promise(self) == P1b(self)

P2a(self) == /\ pc[self] = "P2a"
             /\ ~ \E p \in acceptReq : p.bal = self[2]
             /\ \E v \in {x \in Value : SafeAt(self[2], x)}:
                  acceptReq' = (acceptReq \cup {[bal |-> self[2], val |-> v]})
             /\ pc' = [pc EXCEPT ![self] = "Done"]
             /\ UNCHANGED << maxPromised, acceptedBallot, acceptedValue, 
                             prepareReq, promises, accepted, learned >>

Propose(self) == P2a(self)

P2b(self) == /\ pc[self] = "P2b"
             /\ \E p \in {x \in acceptReq : x.bal >= maxPromised[self[2]]}:
                  /\ maxPromised' = [maxPromised EXCEPT ![self[2]] = p.bal]
                  /\ acceptedBallot' = [acceptedBallot EXCEPT ![self[2]] = p.bal]
                  /\ acceptedValue' = [acceptedValue EXCEPT ![self[2]] = p.val]
                  /\ accepted' = (          accepted \cup
                                  {[acc |-> self[2], bal |-> p.bal, val |-> p.val]})
             /\ pc' = [pc EXCEPT ![self] = "P2b"]
             /\ UNCHANGED << prepareReq, promises, acceptReq, learned >>

Accept(self) == P2b(self)

LearnStep(self) == /\ pc[self] = "LearnStep"
                   /\ self[2] \notin learned /\ Chosen(self[2])
                   /\ learned' = (learned \cup {self[2]})
                   /\ pc' = [pc EXCEPT ![self] = "Done"]
                   /\ UNCHANGED << maxPromised, acceptedBallot, acceptedValue, 
                                   prepareReq, promises, acceptReq, accepted >>

Learner(self) == LearnStep(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == (\E self \in {<<"prepare", b>> : b \in Ballot}: Prepare(self))
           \/ (\E self \in {<<"promise", a>> : a \in Acceptor}: Promise(self))
           \/ (\E self \in {<<"propose", b>> : b \in Ballot}: Propose(self))
           \/ (\E self \in {<<"accept", a>> : a \in Acceptor}: Accept(self))
           \/ (\E self \in {<<"learn", v>> : v \in Value}: Learner(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"prepare", b>> : b \in Ballot} : WF_vars(Prepare(self))
        /\ \A self \in {<<"promise", a>> : a \in Acceptor} : WF_vars(Promise(self))
        /\ \A self \in {<<"propose", b>> : b \in Ballot} : WF_vars(Propose(self))
        /\ \A self \in {<<"accept", a>> : a \in Acceptor} : WF_vars(Accept(self))
        /\ \A self \in {<<"learn", v>> : v \in Value} : WF_vars(Learner(self))

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION

Phase1a(b) == b \in Ballot /\ P1a(<<"prepare", b>>)
Phase1b(a) == a \in Acceptor /\ P1b(<<"promise", a>>)
Phase2a(b) == b \in Ballot /\ P2a(<<"propose", b>>)
Phase2b(a) == a \in Acceptor /\ P2b(<<"accept", a>>)
Learn(v) == v \in Value /\ LearnStep(<<"learn", v>>)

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
