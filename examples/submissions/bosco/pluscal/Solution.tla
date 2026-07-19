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

(* --algorithm BoscoFrontEnd {
variables
  proposal \in [Correct -> Value],
  phase = [p \in Correct |-> "propose"],
  sentVotes = {},
  receivedVotes = [p \in Correct |-> {}],
  result = [p \in Correct |-> None];

define {
  Responders(p) ==
    {sender \in Node :
      \E value \in Value :
        VoteOf(sender, value) \in receivedVotes[p]}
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
}

fair process (VoteSender \in
  {<<"send", p>> : p \in Correct}) {
PCSendVote:
  await phase[self[2]] = "propose";
  phase[self[2]] := "collect";
  sentVotes := sentVotes \cup
    {VoteOf(self[2], proposal[self[2]])};
  goto PCSendVote;
}

fair process (CorrectVoteReceiver \in
  {<<"receive-correct", receiver, sender>> :
     receiver \in Correct, sender \in Correct}) {
PCReceiveCorrect:
  await phase[self[2]] = "collect"
        /\ VoteOf(self[3], proposal[self[3]])
             \in sentVotes
        /\ VoteOf(self[3], proposal[self[3]])
             \notin receivedVotes[self[2]];
  receivedVotes[self[2]] :=
    receivedVotes[self[2]] \cup
      {VoteOf(self[3], proposal[self[3]])};
  goto PCReceiveCorrect;
}

process (FaultyVoteReceiver \in
  {<<"receive-faulty", receiver, sender, value>> :
     receiver \in Correct, sender \in Faulty, value \in Value}) {
PCReceiveFaulty:
  await phase[self[2]] = "collect"
        /\ VoteOf(self[3], self[4])
             \notin receivedVotes[self[2]];
  receivedVotes[self[2]] :=
    receivedVotes[self[2]] \cup
      {VoteOf(self[3], self[4])};
  goto PCReceiveFaulty;
}

fair process (EarlyDecider \in
  {<<"early", p, value>> : p \in Correct, value \in Value}) {
PCEarly:
  await phase[self[2]] = "collect"
        /\ Cardinality(Responders(self[2])) >= ResponseThreshold
        /\ self[3] \in HighValues(self[2]);
  phase[self[2]] := "early";
  result[self[2]] := self[3];
  goto PCEarly;
}

fair process (FallbackInvoker \in
  {<<"fallback", p, value>> : p \in Correct, value \in Value}) {
PCFallback:
  await phase[self[2]] = "collect"
        /\ Cardinality(Responders(self[2])) >= ResponseThreshold
        /\ HighValues(self[2]) = {}
        /\ FallbackValue(self[2], self[3]);
  phase[self[2]] := "fallback";
  result[self[2]] := self[3];
  goto PCFallback;
}
} *)

\* BEGIN TRANSLATION
VARIABLES proposal, phase, sentVotes, receivedVotes, result, pc

(* define statement *)
Responders(p) ==
  {sender \in Node :
    \E value \in Value :
      VoteOf(sender, value) \in receivedVotes[p]}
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


vars == << proposal, phase, sentVotes, receivedVotes, result, pc >>

ProcSet == ({<<"send", p>> : p \in Correct}) \cup ({<<"receive-correct", receiver, sender>> :
                                                      receiver \in Correct, sender \in Correct}) \cup ({<<"receive-faulty", receiver, sender, value>> :
                                                                                                          receiver \in Correct, sender \in Faulty, value \in Value}) \cup ({<<"early", p, value>> : p \in Correct, value \in Value}) \cup ({<<"fallback", p, value>> : p \in Correct, value \in Value})

Init == (* Global variables *)
        /\ proposal \in [Correct -> Value]
        /\ phase = [p \in Correct |-> "propose"]
        /\ sentVotes = {}
        /\ receivedVotes = [p \in Correct |-> {}]
        /\ result = [p \in Correct |-> None]
        /\ pc = [self \in ProcSet |-> CASE self \in {<<"send", p>> : p \in Correct} -> "PCSendVote"
                                        [] self \in {<<"receive-correct", receiver, sender>> :
                                                       receiver \in Correct, sender \in Correct} -> "PCReceiveCorrect"
                                        [] self \in {<<"receive-faulty", receiver, sender, value>> :
                                                       receiver \in Correct, sender \in Faulty, value \in Value} -> "PCReceiveFaulty"
                                        [] self \in {<<"early", p, value>> : p \in Correct, value \in Value} -> "PCEarly"
                                        [] self \in {<<"fallback", p, value>> : p \in Correct, value \in Value} -> "PCFallback"]

PCSendVote(self) == /\ pc[self] = "PCSendVote"
                    /\ phase[self[2]] = "propose"
                    /\ phase' = [phase EXCEPT ![self[2]] = "collect"]
                    /\ sentVotes' = (           sentVotes \cup
                                     {VoteOf(self[2], proposal[self[2]])})
                    /\ pc' = [pc EXCEPT ![self] = "PCSendVote"]
                    /\ UNCHANGED << proposal, receivedVotes, result >>

VoteSender(self) == PCSendVote(self)

PCReceiveCorrect(self) == /\ pc[self] = "PCReceiveCorrect"
                          /\ phase[self[2]] = "collect"
                             /\ VoteOf(self[3], proposal[self[3]])
                                  \in sentVotes
                             /\ VoteOf(self[3], proposal[self[3]])
                                  \notin receivedVotes[self[2]]
                          /\ receivedVotes' = [receivedVotes EXCEPT ![self[2]] = receivedVotes[self[2]] \cup
                                                                                   {VoteOf(self[3], proposal[self[3]])}]
                          /\ pc' = [pc EXCEPT ![self] = "PCReceiveCorrect"]
                          /\ UNCHANGED << proposal, phase, sentVotes, result >>

CorrectVoteReceiver(self) == PCReceiveCorrect(self)

PCReceiveFaulty(self) == /\ pc[self] = "PCReceiveFaulty"
                         /\ phase[self[2]] = "collect"
                            /\ VoteOf(self[3], self[4])
                                 \notin receivedVotes[self[2]]
                         /\ receivedVotes' = [receivedVotes EXCEPT ![self[2]] = receivedVotes[self[2]] \cup
                                                                                  {VoteOf(self[3], self[4])}]
                         /\ pc' = [pc EXCEPT ![self] = "PCReceiveFaulty"]
                         /\ UNCHANGED << proposal, phase, sentVotes, result >>

FaultyVoteReceiver(self) == PCReceiveFaulty(self)

PCEarly(self) == /\ pc[self] = "PCEarly"
                 /\ phase[self[2]] = "collect"
                    /\ Cardinality(Responders(self[2])) >= ResponseThreshold
                    /\ self[3] \in HighValues(self[2])
                 /\ phase' = [phase EXCEPT ![self[2]] = "early"]
                 /\ result' = [result EXCEPT ![self[2]] = self[3]]
                 /\ pc' = [pc EXCEPT ![self] = "PCEarly"]
                 /\ UNCHANGED << proposal, sentVotes, receivedVotes >>

EarlyDecider(self) == PCEarly(self)

PCFallback(self) == /\ pc[self] = "PCFallback"
                    /\ phase[self[2]] = "collect"
                       /\ Cardinality(Responders(self[2])) >= ResponseThreshold
                       /\ HighValues(self[2]) = {}
                       /\ FallbackValue(self[2], self[3])
                    /\ phase' = [phase EXCEPT ![self[2]] = "fallback"]
                    /\ result' = [result EXCEPT ![self[2]] = self[3]]
                    /\ pc' = [pc EXCEPT ![self] = "PCFallback"]
                    /\ UNCHANGED << proposal, sentVotes, receivedVotes >>

FallbackInvoker(self) == PCFallback(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == (\E self \in {<<"send", p>> : p \in Correct}: VoteSender(self))
           \/ (\E self \in {<<"receive-correct", receiver, sender>> :
                              receiver \in Correct, sender \in Correct}: CorrectVoteReceiver(self))
           \/ (\E self \in {<<"receive-faulty", receiver, sender, value>> :
                              receiver \in Correct, sender \in Faulty, value \in Value}: FaultyVoteReceiver(self))
           \/ (\E self \in {<<"early", p, value>> : p \in Correct, value \in Value}: EarlyDecider(self))
           \/ (\E self \in {<<"fallback", p, value>> : p \in Correct, value \in Value}: FallbackInvoker(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"send", p>> : p \in Correct} : WF_vars(VoteSender(self))
        /\ \A self \in {<<"receive-correct", receiver, sender>> :
                          receiver \in Correct, sender \in Correct} : WF_vars(CorrectVoteReceiver(self))
        /\ \A self \in {<<"early", p, value>> : p \in Correct, value \in Value} : WF_vars(EarlyDecider(self))
        /\ \A self \in {<<"fallback", p, value>> : p \in Correct, value \in Value} : WF_vars(FallbackInvoker(self))

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION

SendVote(p) ==
  /\ p \in Correct
  /\ PCSendVote(<<"send", p>>)

ReceiveVote(receiver, sender, value) ==
  /\ receiver \in Correct
  /\ sender \in Node
  /\ value \in Value
  /\ IF sender \in Correct
     THEN /\ value = proposal[sender]
          /\ PCReceiveCorrect(
               <<"receive-correct", receiver, sender>>)
     ELSE PCReceiveFaulty(
            <<"receive-faulty", receiver, sender, value>>)

EarlyDecide(p, value) ==
  /\ p \in Correct
  /\ value \in Value
  /\ PCEarly(<<"early", p, value>>)

EnterFallback(p, value) ==
  /\ p \in Correct
  /\ value \in Value
  /\ PCFallback(<<"fallback", p, value>>)

ProposalValues == {proposal[p] : p \in Correct}

TypeOK ==
  /\ proposal \in [Correct -> Value]
  /\ phase \in [Correct -> Stage]
  /\ sentVotes \subseteq Vote
  /\ receivedVotes \in [Correct -> SUBSET Vote]
  /\ result \in [Correct -> Value \cup {None}]
  /\ pc \in [ProcSet -> STRING]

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
