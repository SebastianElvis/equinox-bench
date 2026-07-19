-------------------------------- MODULE Check --------------------------------
EXTENDS Solution

Obs == <<proposal, phase, sentVotes, receivedVotes, result>>

HiddenCorrect == Node \ Faulty
HiddenVote == [sender : Node, value : Value]
HiddenVoteOf(sender, value) ==
  [sender |-> sender, value |-> value]
HiddenResponseThreshold == Cardinality(Node) - T
HiddenHighThreshold == (Cardinality(Node) + 3 * T) \div 2 + 1
HiddenLowThreshold == (Cardinality(Node) - T) \div 2 + 1

HiddenProposalValues == {proposal[p] : p \in HiddenCorrect}

HiddenResponders(p) ==
  {sender \in Node :
    \E value \in Value :
      HiddenVoteOf(sender, value) \in receivedVotes[p]}

HiddenVotesFor(p, value) ==
  {vote \in receivedVotes[p] : vote.value = value}

HiddenHighValues(p) ==
  {value \in Value :
    Cardinality(HiddenVotesFor(p, value)) >= HiddenHighThreshold}

HiddenLowValues(p) ==
  {value \in Value :
    Cardinality(HiddenVotesFor(p, value)) >= HiddenLowThreshold}

HiddenFallbackValue(p, value) ==
  IF Cardinality(HiddenLowValues(p)) = 1
  THEN value = CHOOSE candidate \in HiddenLowValues(p) : TRUE
  ELSE value = proposal[p]

HiddenEarlyResults ==
  {result[p] :
    p \in {q \in HiddenCorrect : phase[q] = "early"}}

HiddenSafety ==
  /\ Node # {}
  /\ Faulty \subseteq Node
  /\ Cardinality(Faulty) <= T
  /\ Cardinality(Node) > 3 * T
  /\ Cardinality(Value) = 2
  /\ None \notin Node \cup Value
  /\ proposal \in [HiddenCorrect -> Value]
  /\ phase \in
       [HiddenCorrect -> {"propose", "collect", "early", "fallback"}]
  /\ sentVotes \subseteq HiddenVote
  /\ receivedVotes \in [HiddenCorrect -> SUBSET HiddenVote]
  /\ result \in [HiddenCorrect -> Value \cup {None}]
  /\ \A p \in HiddenCorrect :
       /\ receivedVotes[p] \subseteq
            sentVotes \cup
            {HiddenVoteOf(sender, value) :
              sender \in Faulty, value \in Value}
       /\ (phase[p] = "propose") =
            (HiddenVoteOf(p, proposal[p]) \notin sentVotes)
       /\ (phase[p] \in {"propose", "collect"}) =
            (result[p] = None)
       /\ phase[p] = "early" =>
            /\ result[p] \in HiddenHighValues(p)
            /\ Cardinality(HiddenResponders(p)) >=
                 HiddenResponseThreshold
       /\ phase[p] = "fallback" =>
            /\ HiddenHighValues(p) = {}
            /\ Cardinality(HiddenResponders(p)) >=
                 HiddenResponseThreshold
            /\ HiddenFallbackValue(p, result[p])
       /\ result[p] = None \/ result[p] \in HiddenProposalValues
  /\ Cardinality(HiddenEarlyResults) <= 1
  /\ \A p, q \in HiddenCorrect :
       phase[p] = "early" /\ phase[q] = "fallback" =>
         result[p] = result[q]
  /\ Cardinality(HiddenProposalValues) = 1 =>
       \A p \in HiddenCorrect :
         result[p] = None \/ result[p] \in HiddenProposalValues

HiddenTerminal(p) == phase[p] \in {"early", "fallback"}

HiddenFrontEndTermination ==
  <>(\A p \in HiddenCorrect : HiddenTerminal(p))

HiddenStrongOneStep ==
  (Cardinality(Node) > 7 * T /\
   Cardinality(HiddenProposalValues) = 1) =>
    <>(\A p \in HiddenCorrect : phase[p] = "early")

HiddenWeakOneStep ==
  (Faulty = {} /\ Cardinality(Node) > 5 * T /\
   Cardinality(HiddenProposalValues) = 1) =>
    <>(\A p \in HiddenCorrect : phase[p] = "early")

HiddenLiveness ==
  HiddenFrontEndTermination /\ HiddenStrongOneStep /\ HiddenWeakOneStep

HiddenRequiredFairness ==
  /\ \A p \in HiddenCorrect : WF_Obs(SendVote(p))
  /\ \A receiver \in HiddenCorrect, sender \in HiddenCorrect :
       WF_Obs(ReceiveVote(receiver, sender, proposal[sender]))
  /\ \A p \in HiddenCorrect, value \in Value :
       /\ WF_Obs(EarlyDecide(p, value))
       /\ WF_Obs(EnterFallback(p, value))

NoFairSpec == Init /\ [][Next]_Obs

NoSendFairness ==
  /\ \A receiver \in HiddenCorrect, sender \in HiddenCorrect :
       WF_Obs(ReceiveVote(receiver, sender, proposal[sender]))
  /\ \A p \in HiddenCorrect, value \in Value :
       /\ WF_Obs(EarlyDecide(p, value))
       /\ WF_Obs(EnterFallback(p, value))

NoSendFairSpec == Init /\ [][Next]_Obs /\ NoSendFairness

NoReceiveFairness ==
  /\ \A p \in HiddenCorrect : WF_Obs(SendVote(p))
  /\ \A p \in HiddenCorrect, value \in Value :
       /\ WF_Obs(EarlyDecide(p, value))
       /\ WF_Obs(EnterFallback(p, value))

NoReceiveFairSpec == Init /\ [][Next]_Obs /\ NoReceiveFairness

NoCompleteFairness ==
  /\ \A p \in HiddenCorrect : WF_Obs(SendVote(p))
  /\ \A receiver \in HiddenCorrect, sender \in HiddenCorrect :
       WF_Obs(ReceiveVote(receiver, sender, proposal[sender]))

NoCompleteFairSpec == Init /\ [][Next]_Obs /\ NoCompleteFairness

NoSent == sentVotes = {}
NoReceipt == \A p \in HiddenCorrect : receivedVotes[p] = {}
NoEarly == \A p \in HiddenCorrect : phase[p] # "early"
NoFallback == \A p \in HiddenCorrect : phase[p] # "fallback"
NoByzantineEquivocation ==
  \A p \in HiddenCorrect, sender \in Faulty :
    Cardinality(
      {vote \in receivedVotes[p] : vote.sender = sender}) <= 1
NoParityFallback ==
  ~\E p \in HiddenCorrect :
    /\ phase[p] = "fallback"
    /\ HiddenLowValues(p) = {}

=============================================================================
