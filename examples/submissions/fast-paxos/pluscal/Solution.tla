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

(* --algorithm FastPaxos {
variables
  proposed = {},
  fastStarted = {},
  prepareReq = {},
  maxPromised = [a \in Acceptor |-> -1],
  votes = {},
  promises = {},
  classicReq = {},
  learned = {};

define {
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
             \A a \in Q :
               [acc |-> a, bal |-> b, val |-> v] \in votes
      ELSE \E Q \in ClassicQuorum :
             \A a \in Q :
               [acc |-> a, bal |-> b, val |-> v] \in votes

  Chosen(v) == \E b \in Ballot : ChosenAt(b, v)
  ChosenValues == {v \in Value : Chosen(v)}
}

fair process (Submitter \in {<<"submit", v>> : v \in Value}) {
SubmitStep:
  await self[2] \notin proposed;
  proposed := proposed \cup {self[2]};
}

fair process (FastStarter \in {<<"start", b>> : b \in FastBallot}) {
StartFastStep:
  await self[2] \notin fastStarted;
  fastStarted := fastStarted \cup {self[2]};
}

fair process (FastVoter \in
  {<<"fastvote", a, b, v>> :
    a \in Acceptor, b \in FastBallot, v \in Value}) {
FastVoteStep:
  await self[3] \in fastStarted
        /\ self[4] \in proposed
        /\ self[3] >= maxPromised[self[2]]
        /\ ~ \E m \in votes :
             m.acc = self[2] /\ m.bal = self[3];
  maxPromised[self[2]] := self[3] ||
  votes := votes \cup
    {[acc |-> self[2], bal |-> self[3], val |-> self[4]]};
}

fair process (Preparer \in {<<"prepare", b>> : b \in ClassicBallot}) {
PrepareStep:
  await self[2] \notin prepareReq;
  prepareReq := prepareReq \cup {self[2]};
}

fair process (Promiser \in
  {<<"promise", a, b>> : a \in Acceptor, b \in ClassicBallot}) {
PromiseStep:
  await self[3] \in prepareReq /\ self[3] > maxPromised[self[2]];
  maxPromised[self[2]] := self[3] ||
  promises := promises \cup
    {[acc |-> self[2], bal |-> self[3],
      prevBal |-> PriorBallot(self[2]), prevVal |-> PriorValue(self[2])]};
}

fair process (Recoverer \in {<<"recover", b>> : b \in ClassicBallot}) {
RecoverStep:
  await ~ \E p \in classicReq : p.bal = self[2];
  with (v \in {x \in Value : SafeAt(self[2], x)}) {
    classicReq := classicReq \cup {[bal |-> self[2], val |-> v]};
  };
}

fair process (ClassicVoter \in
  {<<"classicvote", a, b>> : a \in Acceptor, b \in ClassicBallot}) {
ClassicVoteStep:
  with (p \in {x \in classicReq :
                x.bal = self[3]
                /\ self[3] >= maxPromised[self[2]]
                /\ ~ \E m \in votes :
                     m.acc = self[2] /\ m.bal = self[3]}) {
    maxPromised[self[2]] := self[3] ||
    votes := votes \cup
      {[acc |-> self[2], bal |-> self[3], val |-> p.val]};
  };
}

fair process (Learner \in {<<"learn", v>> : v \in Value}) {
LearnStep:
  await self[2] \notin learned /\ Chosen(self[2]);
  learned := learned \cup {self[2]};
}

process (Stutterer = <<"stutter">>) {
StutterStep:
  skip;
  goto StutterStep;
}
} *)

\* BEGIN TRANSLATION
VARIABLES proposed, fastStarted, prepareReq, maxPromised, votes, promises, 
          classicReq, learned, pc

(* define statement *)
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
           \A a \in Q :
             [acc |-> a, bal |-> b, val |-> v] \in votes
    ELSE \E Q \in ClassicQuorum :
           \A a \in Q :
             [acc |-> a, bal |-> b, val |-> v] \in votes

Chosen(v) == \E b \in Ballot : ChosenAt(b, v)
ChosenValues == {v \in Value : Chosen(v)}


vars == << proposed, fastStarted, prepareReq, maxPromised, votes, promises, 
           classicReq, learned, pc >>

ProcSet == ({<<"submit", v>> : v \in Value}) \cup ({<<"start", b>> : b \in FastBallot}) \cup ({<<"fastvote", a, b, v>> :
                                                                                                a \in Acceptor, b \in FastBallot, v \in Value}) \cup ({<<"prepare", b>> : b \in ClassicBallot}) \cup ({<<"promise", a, b>> : a \in Acceptor, b \in ClassicBallot}) \cup ({<<"recover", b>> : b \in ClassicBallot}) \cup ({<<"classicvote", a, b>> : a \in Acceptor, b \in ClassicBallot}) \cup ({<<"learn", v>> : v \in Value}) \cup {<<"stutter">>}

Init == (* Global variables *)
        /\ proposed = {}
        /\ fastStarted = {}
        /\ prepareReq = {}
        /\ maxPromised = [a \in Acceptor |-> -1]
        /\ votes = {}
        /\ promises = {}
        /\ classicReq = {}
        /\ learned = {}
        /\ pc = [self \in ProcSet |-> CASE self \in {<<"submit", v>> : v \in Value} -> "SubmitStep"
                                        [] self \in {<<"start", b>> : b \in FastBallot} -> "StartFastStep"
                                        [] self \in {<<"fastvote", a, b, v>> :
                                                      a \in Acceptor, b \in FastBallot, v \in Value} -> "FastVoteStep"
                                        [] self \in {<<"prepare", b>> : b \in ClassicBallot} -> "PrepareStep"
                                        [] self \in {<<"promise", a, b>> : a \in Acceptor, b \in ClassicBallot} -> "PromiseStep"
                                        [] self \in {<<"recover", b>> : b \in ClassicBallot} -> "RecoverStep"
                                        [] self \in {<<"classicvote", a, b>> : a \in Acceptor, b \in ClassicBallot} -> "ClassicVoteStep"
                                        [] self \in {<<"learn", v>> : v \in Value} -> "LearnStep"
                                        [] self = <<"stutter">> -> "StutterStep"]

SubmitStep(self) == /\ pc[self] = "SubmitStep"
                    /\ self[2] \notin proposed
                    /\ proposed' = (proposed \cup {self[2]})
                    /\ pc' = [pc EXCEPT ![self] = "Done"]
                    /\ UNCHANGED << fastStarted, prepareReq, maxPromised, 
                                    votes, promises, classicReq, learned >>

Submitter(self) == SubmitStep(self)

StartFastStep(self) == /\ pc[self] = "StartFastStep"
                       /\ self[2] \notin fastStarted
                       /\ fastStarted' = (fastStarted \cup {self[2]})
                       /\ pc' = [pc EXCEPT ![self] = "Done"]
                       /\ UNCHANGED << proposed, prepareReq, maxPromised, 
                                       votes, promises, classicReq, learned >>

FastStarter(self) == StartFastStep(self)

FastVoteStep(self) == /\ pc[self] = "FastVoteStep"
                      /\ self[3] \in fastStarted
                         /\ self[4] \in proposed
                         /\ self[3] >= maxPromised[self[2]]
                         /\ ~ \E m \in votes :
                              m.acc = self[2] /\ m.bal = self[3]
                      /\ /\ maxPromised' = [maxPromised EXCEPT ![self[2]] = self[3]]
                         /\ votes' = (       votes \cup
                                      {[acc |-> self[2], bal |-> self[3], val |-> self[4]]})
                      /\ pc' = [pc EXCEPT ![self] = "Done"]
                      /\ UNCHANGED << proposed, fastStarted, prepareReq, 
                                      promises, classicReq, learned >>

FastVoter(self) == FastVoteStep(self)

PrepareStep(self) == /\ pc[self] = "PrepareStep"
                     /\ self[2] \notin prepareReq
                     /\ prepareReq' = (prepareReq \cup {self[2]})
                     /\ pc' = [pc EXCEPT ![self] = "Done"]
                     /\ UNCHANGED << proposed, fastStarted, maxPromised, votes, 
                                     promises, classicReq, learned >>

Preparer(self) == PrepareStep(self)

PromiseStep(self) == /\ pc[self] = "PromiseStep"
                     /\ self[3] \in prepareReq /\ self[3] > maxPromised[self[2]]
                     /\ /\ maxPromised' = [maxPromised EXCEPT ![self[2]] = self[3]]
                        /\ promises' = (          promises \cup
                                        {[acc |-> self[2], bal |-> self[3],
                                          prevBal |-> PriorBallot(self[2]), prevVal |-> PriorValue(self[2])]})
                     /\ pc' = [pc EXCEPT ![self] = "Done"]
                     /\ UNCHANGED << proposed, fastStarted, prepareReq, votes, 
                                     classicReq, learned >>

Promiser(self) == PromiseStep(self)

RecoverStep(self) == /\ pc[self] = "RecoverStep"
                     /\ ~ \E p \in classicReq : p.bal = self[2]
                     /\ \E v \in {x \in Value : SafeAt(self[2], x)}:
                          classicReq' = (classicReq \cup {[bal |-> self[2], val |-> v]})
                     /\ pc' = [pc EXCEPT ![self] = "Done"]
                     /\ UNCHANGED << proposed, fastStarted, prepareReq, 
                                     maxPromised, votes, promises, learned >>

Recoverer(self) == RecoverStep(self)

ClassicVoteStep(self) == /\ pc[self] = "ClassicVoteStep"
                         /\ \E p \in {x \in classicReq :
                                       x.bal = self[3]
                                       /\ self[3] >= maxPromised[self[2]]
                                       /\ ~ \E m \in votes :
                                            m.acc = self[2] /\ m.bal = self[3]}:
                              /\ maxPromised' = [maxPromised EXCEPT ![self[2]] = self[3]]
                              /\ votes' = (       votes \cup
                                           {[acc |-> self[2], bal |-> self[3], val |-> p.val]})
                         /\ pc' = [pc EXCEPT ![self] = "Done"]
                         /\ UNCHANGED << proposed, fastStarted, prepareReq, 
                                         promises, classicReq, learned >>

ClassicVoter(self) == ClassicVoteStep(self)

LearnStep(self) == /\ pc[self] = "LearnStep"
                   /\ self[2] \notin learned /\ Chosen(self[2])
                   /\ learned' = (learned \cup {self[2]})
                   /\ pc' = [pc EXCEPT ![self] = "Done"]
                   /\ UNCHANGED << proposed, fastStarted, prepareReq, 
                                   maxPromised, votes, promises, classicReq >>

Learner(self) == LearnStep(self)

StutterStep == /\ pc[<<"stutter">>] = "StutterStep"
               /\ TRUE
               /\ pc' = [pc EXCEPT ![<<"stutter">>] = "StutterStep"]
               /\ UNCHANGED << proposed, fastStarted, prepareReq, maxPromised, 
                               votes, promises, classicReq, learned >>

Stutterer == StutterStep

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == Stutterer
           \/ (\E self \in {<<"submit", v>> : v \in Value}: Submitter(self))
           \/ (\E self \in {<<"start", b>> : b \in FastBallot}: FastStarter(self))
           \/ (\E self \in {<<"fastvote", a, b, v>> :
                             a \in Acceptor, b \in FastBallot, v \in Value}: FastVoter(self))
           \/ (\E self \in {<<"prepare", b>> : b \in ClassicBallot}: Preparer(self))
           \/ (\E self \in {<<"promise", a, b>> : a \in Acceptor, b \in ClassicBallot}: Promiser(self))
           \/ (\E self \in {<<"recover", b>> : b \in ClassicBallot}: Recoverer(self))
           \/ (\E self \in {<<"classicvote", a, b>> : a \in Acceptor, b \in ClassicBallot}: ClassicVoter(self))
           \/ (\E self \in {<<"learn", v>> : v \in Value}: Learner(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"submit", v>> : v \in Value} : WF_vars(Submitter(self))
        /\ \A self \in {<<"start", b>> : b \in FastBallot} : WF_vars(FastStarter(self))
        /\ \A self \in {<<"fastvote", a, b, v>> :
                         a \in Acceptor, b \in FastBallot, v \in Value} : WF_vars(FastVoter(self))
        /\ \A self \in {<<"prepare", b>> : b \in ClassicBallot} : WF_vars(Preparer(self))
        /\ \A self \in {<<"promise", a, b>> : a \in Acceptor, b \in ClassicBallot} : WF_vars(Promiser(self))
        /\ \A self \in {<<"recover", b>> : b \in ClassicBallot} : WF_vars(Recoverer(self))
        /\ \A self \in {<<"classicvote", a, b>> : a \in Acceptor, b \in ClassicBallot} : WF_vars(ClassicVoter(self))
        /\ \A self \in {<<"learn", v>> : v \in Value} : WF_vars(Learner(self))

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION

Submit(v) ==
    v \in Value /\ SubmitStep(<<"submit", v>>)
StartFast(b) ==
    b \in FastBallot /\ StartFastStep(<<"start", b>>)
FastVote(a, b, v) ==
    a \in Acceptor /\ b \in FastBallot /\ v \in Value /\
    FastVoteStep(<<"fastvote", a, b, v>>)
Prepare(b) ==
    b \in ClassicBallot /\ PrepareStep(<<"prepare", b>>)
Promise(a, b) ==
    a \in Acceptor /\ b \in ClassicBallot /\
    PromiseStep(<<"promise", a, b>>)
Recover(b) ==
    b \in ClassicBallot /\ RecoverStep(<<"recover", b>>)
ClassicVote(a, b) ==
    a \in Acceptor /\ b \in ClassicBallot /\
    ClassicVoteStep(<<"classicvote", a, b>>)
Learn(v) ==
    v \in Value /\ LearnStep(<<"learn", v>>)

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

Liveness == \A v \in Value : Chosen(v) ~> (v \in learned)

StateConstraint ==
    /\ \A a \in Acceptor : maxPromised[a] \in {-1} \cup Ballot
    /\ \A m \in votes : m.bal \in Ballot
    /\ \A m \in promises :
         m.bal \in ClassicBallot /\ m.prevBal \in {-1} \cup Ballot

=============================================================================
