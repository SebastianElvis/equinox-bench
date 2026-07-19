------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, Sequences, TLC

CONSTANTS Node, Faulty, T, MaxRound, MaxBVEvents, MaxAuxEvents,
          MaxCorrectSends, Zero, One, None

Correct == Node \ Faulty
Bit == {Zero, One}
Round == 0..MaxRound
Stage == {"start", "broadcast", "auxiliary", "terminal"}
BitOrNone == Bit \cup {None}
RoundOrNone == Round \cup {None}

BVRecord == [sender : Correct, round : Round, bit : Bit]

VARIABLES input, round, estimate, stage, bvSent, bvSeen, contestants,
          firstDelivered, auxSent, auxSeen, qualifier, decision, decisionRound

vars == <<input, round, estimate, stage, bvSent, bvSeen, contestants,
          firstDelivered, auxSent, auxSeen, qualifier, decision, decisionRound>>

Parity(r) == IF r % 2 = 0 THEN Zero ELSE One

Assumptions ==
    /\ Node # {}
    /\ Faulty \subseteq Node
    /\ T \in Nat
    /\ Cardinality(Faulty) <= T
    /\ 3 * T < Cardinality(Node)
    /\ MaxRound \in Nat
    /\ MaxBVEvents \in Nat \ {0}
    /\ MaxAuxEvents \in Nat \ {0}
    /\ MaxCorrectSends \in Nat \ {0}
    /\ Cardinality({Zero, One, None}) = 3
    /\ None \notin Node

TypeOK ==
    /\ Assumptions
    /\ input \in [Correct -> Bit]
    /\ round \in [Correct -> Round]
    /\ estimate \in [Correct -> Bit]
    /\ stage \in [Correct -> Stage]
    /\ bvSent \subseteq BVRecord
    /\ bvSeen \in [Correct -> [Round -> [Bit -> SUBSET Node]]]
    /\ contestants \in [Correct -> [Round -> SUBSET Bit]]
    /\ firstDelivered \in [Correct -> [Round -> BitOrNone]]
    /\ auxSent \in [Correct -> [Round -> SUBSET Bit]]
    /\ auxSeen \in [Correct -> [Round -> [Node -> SUBSET Bit]]]
    /\ qualifier \in [Correct -> [Round -> SUBSET Bit]]
    /\ decision \in [Correct -> BitOrNone]
    /\ decisionRound \in [Correct -> RoundOrNone]

Init ==
    /\ input \in [Correct -> Bit]
    /\ round = [p \in Correct |-> 0]
    /\ estimate = input
    /\ stage = [p \in Correct |-> "start"]
    /\ bvSent = {}
    /\ bvSeen =
         [p \in Correct |->
           [r \in Round |-> [v \in Bit |-> {}]]]
    /\ contestants =
         [p \in Correct |-> [r \in Round |-> {}]]
    /\ firstDelivered =
         [p \in Correct |-> [r \in Round |-> None]]
    /\ auxSent =
         [p \in Correct |-> [r \in Round |-> {}]]
    /\ auxSeen =
         [p \in Correct |->
           [r \in Round |-> [s \in Node |-> {}]]]
    /\ qualifier =
         [p \in Correct |-> [r \in Round |-> {}]]
    /\ decision = [p \in Correct |-> None]
    /\ decisionRound = [p \in Correct |-> None]

SentRecord(p, r, v) ==
    [sender |-> p, round |-> r, bit |-> v]

HasSent(p, r, v) == SentRecord(p, r, v) \in bvSent

StartBroadcast(p) ==
    /\ p \in Correct
    /\ stage[p] = "start"
    /\ LET r == round[p]
           v == estimate[p]
       IN /\ ~HasSent(p, r, v)
          /\ bvSent' = bvSent \cup {SentRecord(p, r, v)}
          /\ bvSeen' = [bvSeen EXCEPT ![p][r][v] = @ \cup {p}]
    /\ stage' = [stage EXCEPT ![p] = "broadcast"]
    /\ UNCHANGED <<input, round, estimate, contestants, firstDelivered,
                   auxSent, auxSeen, qualifier, decision, decisionRound>>

ReceiveCorrectBV(p, sender, r, v) ==
    /\ p \in Correct
    /\ sender \in Correct
    /\ r \in Round
    /\ v \in Bit
    /\ round[p] = r
    /\ stage[p] \in {"broadcast", "auxiliary"}
    /\ HasSent(sender, r, v)
    /\ sender \notin bvSeen[p][r][v]
    /\ bvSeen' = [bvSeen EXCEPT ![p][r][v] = @ \cup {sender}]
    /\ UNCHANGED <<input, round, estimate, stage, bvSent, contestants,
                   firstDelivered, auxSent, auxSeen, qualifier, decision,
                   decisionRound>>

ByzantineBV(faulty, p, r, v) ==
    /\ faulty \in Faulty
    /\ p \in Correct
    /\ r \in Round
    /\ v \in Bit
    /\ round[p] = r
    /\ stage[p] \in {"broadcast", "auxiliary"}
    /\ faulty \notin bvSeen[p][r][v]
    /\ bvSeen' = [bvSeen EXCEPT ![p][r][v] = @ \cup {faulty}]
    /\ UNCHANGED <<input, round, estimate, stage, bvSent, contestants,
                   firstDelivered, auxSent, auxSeen, qualifier, decision,
                   decisionRound>>

Rebroadcast(p, v) ==
    /\ p \in Correct
    /\ v \in Bit
    /\ stage[p] \in {"broadcast", "auxiliary"}
    /\ LET r == round[p]
       IN /\ Cardinality(bvSeen[p][r][v]) >= T + 1
          /\ ~HasSent(p, r, v)
          /\ bvSent' = bvSent \cup {SentRecord(p, r, v)}
          /\ bvSeen' = [bvSeen EXCEPT ![p][r][v] = @ \cup {p}]
    /\ UNCHANGED <<input, round, estimate, stage, contestants,
                   firstDelivered, auxSent, auxSeen, qualifier, decision,
                   decisionRound>>

Deliver(p, v) ==
    /\ p \in Correct
    /\ v \in Bit
    /\ stage[p] \in {"broadcast", "auxiliary"}
    /\ LET r == round[p]
       IN /\ Cardinality(bvSeen[p][r][v]) >= 2 * T + 1
          /\ v \notin contestants[p][r]
          /\ contestants' =
               [contestants EXCEPT ![p][r] = @ \cup {v}]
          /\ firstDelivered' =
               [firstDelivered EXCEPT
                  ![p][r] = IF @ = None THEN v ELSE @]
    /\ UNCHANGED <<input, round, estimate, stage, bvSent, bvSeen, auxSent,
                   auxSeen, qualifier, decision, decisionRound>>

SendAux(p) ==
    /\ p \in Correct
    /\ stage[p] = "broadcast"
    /\ LET r == round[p]
       IN /\ contestants[p][r] # {}
          /\ auxSent[p][r] = {}
          /\ auxSent' = [auxSent EXCEPT ![p][r] = contestants[p][r]]
          /\ auxSeen' =
               [auxSeen EXCEPT ![p][r][p] = contestants[p][r]]
    /\ stage' = [stage EXCEPT ![p] = "auxiliary"]
    /\ UNCHANGED <<input, round, estimate, bvSent, bvSeen, contestants,
                   firstDelivered, qualifier, decision, decisionRound>>

ReceiveCorrectAux(p, sender, r) ==
    /\ p \in Correct
    /\ sender \in Correct
    /\ r \in Round
    /\ round[p] = r
    /\ stage[p] = "auxiliary"
    /\ auxSent[sender][r] # {}
    /\ auxSeen[p][r][sender] = {}
    /\ auxSeen' =
         [auxSeen EXCEPT ![p][r][sender] = auxSent[sender][r]]
    /\ UNCHANGED <<input, round, estimate, stage, bvSent, bvSeen,
                   contestants, firstDelivered, auxSent, qualifier, decision,
                   decisionRound>>

ByzantineAux(faulty, p, r, values) ==
    /\ faulty \in Faulty
    /\ p \in Correct
    /\ r \in Round
    /\ values \in SUBSET Bit \ {{}}
    /\ round[p] = r
    /\ stage[p] = "auxiliary"
    /\ auxSeen[p][r][faulty] = {}
    /\ auxSeen' =
         [auxSeen EXCEPT ![p][r][faulty] = values]
    /\ UNCHANGED <<input, round, estimate, stage, bvSent, bvSeen,
                   contestants, firstDelivered, auxSent, qualifier, decision,
                   decisionRound>>

AuxUnion(p, r, senders) ==
    UNION {auxSeen[p][r][s] : s \in senders}

FinishRound(p, senders) ==
    /\ p \in Correct
    /\ senders \in SUBSET Node
    /\ Cardinality(senders) = Cardinality(Node) - T
    /\ stage[p] = "auxiliary"
    /\ LET r == round[p]
           q == AuxUnion(p, r, senders)
       IN /\ \A s \in senders : auxSeen[p][r][s] # {}
          /\ q # {}
          /\ q \subseteq contestants[p][r]
          /\ qualifier' = [qualifier EXCEPT ![p][r] = q]
          /\ estimate' =
               [estimate EXCEPT
                  ![p] = IF Cardinality(q) = 1
                         THEN CHOOSE v \in q : TRUE
                         ELSE Parity(r)]
          /\ decision' =
               [decision EXCEPT
                  ![p] =
                    IF @ = None /\ Cardinality(q) = 1
                    THEN CHOOSE v \in q : TRUE
                    ELSE @]
          /\ decisionRound' =
               [decisionRound EXCEPT
                  ![p] =
                    IF decision[p] = None /\ Cardinality(q) = 1
                    THEN r
                    ELSE @]
          /\ IF r < MaxRound
             THEN /\ round' = [round EXCEPT ![p] = r + 1]
                  /\ stage' = [stage EXCEPT ![p] = "start"]
             ELSE /\ UNCHANGED round
                  /\ stage' = [stage EXCEPT ![p] = "terminal"]
    /\ UNCHANGED <<input, bvSent, bvSeen, contestants, firstDelivered,
                   auxSent, auxSeen>>

Next ==
    \/ \E p \in Correct : StartBroadcast(p)
    \/ \E p, sender \in Correct, r \in Round, v \in Bit :
         ReceiveCorrectBV(p, sender, r, v)
    \/ \E faulty \in Faulty, p \in Correct, r \in Round, v \in Bit :
         ByzantineBV(faulty, p, r, v)
    \/ \E p \in Correct, v \in Bit : Rebroadcast(p, v) \/ Deliver(p, v)
    \/ \E p \in Correct : SendAux(p)
    \/ \E p, sender \in Correct, r \in Round :
         ReceiveCorrectAux(p, sender, r)
    \/ \E faulty \in Faulty, p \in Correct, r \in Round,
          values \in SUBSET Bit \ {{}} :
         ByzantineAux(faulty, p, r, values)
    \/ \E p \in Correct, senders \in SUBSET Node :
         FinishRound(p, senders)

FinishSomeRound(p) ==
    \E senders \in SUBSET Node : FinishRound(p, senders)

Fairness ==
    /\ \A p \in Correct : WF_vars(StartBroadcast(p))
    /\ \A p, sender \in Correct, r \in Round, v \in Bit :
         WF_vars(ReceiveCorrectBV(p, sender, r, v))
    /\ \A p \in Correct, v \in Bit :
         WF_vars(Rebroadcast(p, v)) /\ WF_vars(Deliver(p, v))
    /\ \A p \in Correct : WF_vars(SendAux(p))
    /\ \A p, sender \in Correct, r \in Round :
         WF_vars(ReceiveCorrectAux(p, sender, r))
    /\ \A p \in Correct : WF_vars(FinishSomeRound(p))

Spec == Init /\ [][Next]_vars /\ Fairness

Agreement ==
    Cardinality({v \in Bit : \E p \in Correct : decision[p] = v}) <= 1

Validity ==
    \A v \in Bit :
      (\A p \in Correct : input[p] = v) =>
        \A p \in Correct : decision[p] \in {None, v}

BVJustification ==
    \A p \in Correct :
      \A r \in Round :
        \A v \in contestants[p][r] :
          \E sender \in Correct : HasSent(sender, r, v)

EvidenceWellFormed ==
    /\ \A p \in Correct, r \in Round, v \in Bit :
         bvSeen[p][r][v] \subseteq Node
    /\ \A p \in Correct, r \in Round :
         /\ qualifier[p][r] \subseteq contestants[p][r]
         /\ qualifier[p][r] # {} =>
              Cardinality(qualifier[p][r]) \in {1, 2}
    /\ \A p \in Correct :
         /\ (decision[p] = None) = (decisionRound[p] = None)
         /\ decision[p] # None =>
              /\ qualifier[p][decisionRound[p]] = {decision[p]}
              /\ decision[p] = Parity(decisionRound[p])

Safety ==
    TypeOK /\ Agreement /\ Validity /\ BVJustification /\ EvidenceWellFormed

GoodRound(r) ==
    \A p \in Correct : firstDelivered[p][r] = Parity(r)

UniformDelivery ==
    \A p, q \in Correct, r \in Round, v \in Bit :
      v \in contestants[p][r]
        ~> (v \in contestants[q][r]
              \/ round[q] > r
              \/ stage[q] = "terminal")

GoodRoundProgress ==
    \A r \in 0..(MaxRound - 2) :
      GoodRound(r) ~> (\A p \in Correct : decision[p] # None)

Liveness == UniformDelivery /\ GoodRoundProgress

StateConstraint ==
    /\ Cardinality(
         {e \in Correct \X Round \X Bit \X Node :
            e[4] \in bvSeen[e[1]][e[2]][e[3]]}) <= MaxBVEvents
    /\ Cardinality(
         {e \in Correct \X Round \X Node :
            auxSeen[e[1]][e[2]][e[3]] # {}}) <= MaxAuxEvents
    /\ Cardinality(bvSent) <= MaxCorrectSends

=============================================================================
