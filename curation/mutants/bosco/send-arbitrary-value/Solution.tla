------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANTS Node, Faulty, Value, None, T, MaxReceipts

Correct == Node \ Faulty
Vote == [sender : Node, value : Value]
VoteOf(sender, value) == [sender |-> sender, value |-> value]
Stage == {"propose", "collect", "early", "fallback"}
ResponseThreshold == Cardinality(Node) - T
HighThreshold == (Cardinality(Node) + 3 * T) \div 2 + 1
LowThreshold == (Cardinality(Node) - T) \div 2 + 1

VARIABLES proposal, phase, sentVotes, receivedVotes, result

vars == <<proposal, phase, sentVotes, receivedVotes, result>>

ProposalValues == {proposal[p] : p \in Correct}

Responders(p) ==
  {sender \in Node :
    \E value \in Value : VoteOf(sender, value) \in receivedVotes[p]}

VotesFor(p, value) ==
  {vote \in receivedVotes[p] : vote.value = value}

HighValues(p) ==
  {value \in Value :
    Cardinality(VotesFor(p, value)) >= HighThreshold}

LowValues(p) ==
  {value \in Value :
    Cardinality(VotesFor(p, value)) >= LowThreshold}

FallbackValue(p, value) ==
  IF Cardinality(LowValues(p)) = 1
  THEN value = CHOOSE candidate \in LowValues(p) : TRUE
  ELSE value = proposal[p]

Init ==
  /\ proposal \in [Correct -> Value]
  /\ phase = [p \in Correct |-> "propose"]
  /\ sentVotes = {}
  /\ receivedVotes = [p \in Correct |-> {}]
  /\ result = [p \in Correct |-> None]

SendVote(p) ==
  /\ p \in Correct
  /\ phase[p] = "propose"
  /\ phase' = [phase EXCEPT ![p] = "collect"]
  /\ sentVotes' = sentVotes \cup
    {VoteOf(p, CHOOSE value \in Value : value # proposal[p])}
  /\ UNCHANGED <<proposal, receivedVotes, result>>

ReceiveVote(receiver, sender, value) ==
  /\ receiver \in Correct
  /\ phase[receiver] = "collect"
  /\ sender \in Node
  /\ value \in Value
  /\ VoteOf(sender, value) \notin receivedVotes[receiver]
  /\ sender \in Faulty \/ VoteOf(sender, value) \in sentVotes
  /\ receivedVotes' =
       [receivedVotes EXCEPT
          ![receiver] = @ \cup {VoteOf(sender, value)}]
  /\ UNCHANGED <<proposal, phase, sentVotes, result>>

EarlyDecide(p, value) ==
  /\ p \in Correct
  /\ phase[p] = "collect"
  /\ value \in Value
  /\ Cardinality(Responders(p)) >= ResponseThreshold
  /\ value \in HighValues(p)
  /\ phase' = [phase EXCEPT ![p] = "early"]
  /\ result' = [result EXCEPT ![p] = value]
  /\ UNCHANGED <<proposal, sentVotes, receivedVotes>>

EnterFallback(p, value) ==
  /\ p \in Correct
  /\ phase[p] = "collect"
  /\ value \in Value
  /\ Cardinality(Responders(p)) >= ResponseThreshold
  /\ HighValues(p) = {}
  /\ FallbackValue(p, value)
  /\ phase' = [phase EXCEPT ![p] = "fallback"]
  /\ result' = [result EXCEPT ![p] = value]
  /\ UNCHANGED <<proposal, sentVotes, receivedVotes>>

Next ==
  \/ \E p \in Correct : SendVote(p)
  \/ \E receiver \in Correct, sender \in Node, value \in Value :
       ReceiveVote(receiver, sender, value)
  \/ \E p \in Correct, value \in Value : EarlyDecide(p, value)
  \/ \E p \in Correct, value \in Value : EnterFallback(p, value)

Fairness ==
  /\ \A p \in Correct : WF_vars(SendVote(p))
  /\ \A receiver \in Correct, sender \in Correct :
       WF_vars(ReceiveVote(receiver, sender, proposal[sender]))
  /\ \A p \in Correct, value \in Value :
       /\ WF_vars(EarlyDecide(p, value))
       /\ WF_vars(EnterFallback(p, value))

Spec == Init /\ [][Next]_vars /\ Fairness

TypeOK ==
  /\ proposal \in [Correct -> Value]
  /\ phase \in [Correct -> Stage]
  /\ sentVotes \subseteq Vote
  /\ receivedVotes \in [Correct -> SUBSET Vote]
  /\ result \in [Correct -> Value \cup {None}]

AuthenticatedReceipts ==
  \A p \in Correct :
    receivedVotes[p] \subseteq
      sentVotes \cup
      {VoteOf(sender, value) :
        sender \in Faulty, value \in Value}

PhaseCoherence ==
  \A p \in Correct :
    /\ (phase[p] = "propose") =
         (VoteOf(p, proposal[p]) \notin sentVotes)
    /\ (phase[p] \in {"propose", "collect"}) =
         (result[p] = None)

EarlyEvidence ==
  \A p \in Correct :
    phase[p] = "early" =>
      /\ result[p] \in HighValues(p)
      /\ Cardinality(Responders(p)) >= ResponseThreshold

FallbackEvidence ==
  \A p \in Correct :
    phase[p] = "fallback" =>
      /\ HighValues(p) = {}
      /\ Cardinality(Responders(p)) >= ResponseThreshold
      /\ FallbackValue(p, result[p])

EarlyResults ==
  {result[p] : p \in {q \in Correct : phase[q] = "early"}}

EarlyAgreement == Cardinality(EarlyResults) <= 1

EarlyFallbackCompatibility ==
  \A p, q \in Correct :
    phase[p] = "early" /\ phase[q] = "fallback" =>
      result[p] = result[q]

Unanimity ==
  Cardinality(ProposalValues) = 1 =>
    \A p \in Correct :
      result[p] = None \/ result[p] \in ProposalValues

Validity ==
  \A p \in Correct :
    result[p] = None \/ result[p] \in ProposalValues

Safety ==
  /\ Node # {}
  /\ Faulty \subseteq Node
  /\ Cardinality(Faulty) <= T
  /\ Cardinality(Node) > 3 * T
  /\ Cardinality(Value) = 2
  /\ None \notin Node \cup Value
  /\ TypeOK
  /\ AuthenticatedReceipts
  /\ PhaseCoherence
  /\ EarlyEvidence
  /\ FallbackEvidence
  /\ EarlyAgreement
  /\ EarlyFallbackCompatibility
  /\ Unanimity
  /\ Validity

Terminal(p) == phase[p] \in {"early", "fallback"}

FrontEndTermination == <>(\A p \in Correct : Terminal(p))

StrongOneStep ==
  (Cardinality(Node) > 7 * T /\ Cardinality(ProposalValues) = 1) =>
    <>(\A p \in Correct : phase[p] = "early")

WeakOneStep ==
  (Faulty = {} /\ Cardinality(Node) > 5 * T /\
   Cardinality(ProposalValues) = 1) =>
    <>(\A p \in Correct : phase[p] = "early")

Liveness == FrontEndTermination /\ StrongOneStep /\ WeakOneStep

StateConstraint ==
  Cardinality(
    {<<p, vote>> \in Correct \X Vote :
      vote \in receivedVotes[p]}) <= MaxReceipts

Symmetry ==
  {permutation \in Permutations(Node) :
    {permutation[p] : p \in Faulty} = Faulty}

=============================================================================
