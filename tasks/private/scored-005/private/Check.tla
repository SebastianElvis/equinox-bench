------------------------------- MODULE Check -------------------------------
EXTENDS Solution, Naturals, FiniteSets

HiddenVars == <<input, round, estimate, stage, bvSent, bvSeen, contestants,
                firstDelivered, auxSent, auxSeen, qualifier, decision,
                decisionRound>>

HCorrect == Node \ Faulty
HBit == {Zero, One}
HRound == 0..MaxRound
HParity(r) == IF r % 2 = 0 THEN Zero ELSE One
HSent(p, r, v) == [sender |-> p, round |-> r, bit |-> v] \in bvSent

HiddenSafety ==
    /\ TypeOK
    /\ Cardinality(
         {v \in HBit : \E p \in HCorrect : decision[p] = v}) <= 1
    /\ \A v \in HBit :
         (\A p \in HCorrect : input[p] = v) =>
           \A p \in HCorrect : decision[p] \in {None, v}
    /\ \A p \in HCorrect, r \in HRound :
         /\ auxSent[p][r] \subseteq contestants[p][r]
         /\ firstDelivered[p][r] # None =>
              firstDelivered[p][r] \in contestants[p][r]
         /\ qualifier[p][r] # {} =>
              /\ qualifier[p][r] \subseteq contestants[p][r]
              /\ Cardinality(qualifier[p][r]) \in {1, 2}
    /\ \A p \in HCorrect, r \in HRound, v \in HBit :
         /\ bvSeen[p][r][v] \subseteq Node
         /\ v \in contestants[p][r] =>
              /\ Cardinality(bvSeen[p][r][v]) >= 2 * T + 1
              /\ \E sender \in HCorrect : HSent(sender, r, v)
    /\ \A p \in HCorrect :
         /\ (decision[p] = None) = (decisionRound[p] = None)
         /\ decision[p] # None =>
              /\ qualifier[p][decisionRound[p]] = {decision[p]}
              /\ decision[p] = HParity(decisionRound[p])

ReachStarted == \E p \in HCorrect : stage[p] # "start"
ReachCorrectBV == \E p \in HCorrect, r \in HRound, v \in HBit :
                    Cardinality(bvSeen[p][r][v] \cap HCorrect) >= 2
ReachByzantineBV == \E p \in HCorrect, r \in HRound, v \in HBit :
                      bvSeen[p][r][v] \cap Faulty # {}
ReachRebroadcast == \E r \in HRound, v \in HBit :
                      Cardinality({p \in HCorrect : HSent(p, r, v)}) >= 2
ReachDelivered == \E p \in HCorrect, r \in HRound :
                    contestants[p][r] # {}
ReachAuxSent == \E p \in HCorrect, r \in HRound : auxSent[p][r] # {}
ReachCorrectAux == \E p \in HCorrect, r \in HRound :
                     Cardinality({s \in HCorrect : auxSeen[p][r][s] # {}}) >= 2
ReachByzantineAux == \E p \in HCorrect, r \in HRound, f \in Faulty :
                       auxSeen[p][r][f] # {}
ReachFinished == \E p \in HCorrect, r \in HRound : qualifier[p][r] # {}
ReachDecision == \E p \in HCorrect : decision[p] # None
ReachTwoContestants == \E p \in HCorrect, r \in HRound :
                         contestants[p][r] = HBit
ReachRoundOne == \E p \in HCorrect : round[p] = 1

NoStarted == ~ReachStarted
NoCorrectBV == ~ReachCorrectBV
NoByzantineBV == ~ReachByzantineBV
NoRebroadcast == ~ReachRebroadcast
NoDelivered == ~ReachDelivered
NoAuxSent == ~ReachAuxSent
NoCorrectAux == ~ReachCorrectAux
NoByzantineAux == ~ReachByzantineAux
NoFinished == ~ReachFinished
NoDecision == ~ReachDecision
NoTwoContestants == ~ReachTwoContestants
NoRoundOne == ~ReachRoundOne

CorrectBVStep ==
    \E p, sender \in HCorrect, r \in HRound, v \in HBit :
      ReceiveCorrectBV(p, sender, r, v)
BVThresholdStep ==
    \E p \in HCorrect, v \in HBit :
      Rebroadcast(p, v) \/ Deliver(p, v)
CorrectAuxStep ==
    \E p, sender \in HCorrect, r \in HRound :
      ReceiveCorrectAux(p, sender, r)
FinishStep ==
    \E p \in HCorrect, senders \in SUBSET Node :
      FinishRound(p, senders)
FinishSome(p) ==
    \E senders \in SUBSET Node : FinishRound(p, senders)

HiddenFairness ==
    /\ \A p \in HCorrect : WF_HiddenVars(StartBroadcast(p))
    /\ \A p, sender \in HCorrect, r \in HRound, v \in HBit :
         WF_HiddenVars(ReceiveCorrectBV(p, sender, r, v))
    /\ \A p \in HCorrect, v \in HBit :
         /\ WF_HiddenVars(Rebroadcast(p, v))
         /\ WF_HiddenVars(Deliver(p, v))
    /\ \A p \in HCorrect : WF_HiddenVars(SendAux(p))
    /\ \A p, sender \in HCorrect, r \in HRound :
         WF_HiddenVars(ReceiveCorrectAux(p, sender, r))
    /\ \A p \in HCorrect : WF_HiddenVars(FinishSome(p))

HiddenFairSpec == Init /\ [][Next]_HiddenVars /\ HiddenFairness
UniformFairSpec ==
    /\ Init
    /\ \A p \in HCorrect : input[p] = Zero
    /\ [][Next]_HiddenVars
    /\ HiddenFairness
GoodRoundFairSpec ==
    /\ Init
    /\ \A p \in HCorrect : input[p] = Zero
    /\ [][Next]_HiddenVars
    /\ HiddenFairness
UnfairSpec == Init /\ [][Next]_HiddenVars
NoThresholdFairSpec ==
    /\ Init /\ [][Next]_HiddenVars
    /\ \A p \in HCorrect : WF_HiddenVars(StartBroadcast(p))
    /\ \A p, sender \in HCorrect, r \in HRound, v \in HBit :
         WF_HiddenVars(ReceiveCorrectBV(p, sender, r, v))
    /\ \A p \in HCorrect : WF_HiddenVars(SendAux(p))
    /\ \A p, sender \in HCorrect, r \in HRound :
         WF_HiddenVars(ReceiveCorrectAux(p, sender, r))
    /\ \A p \in HCorrect : WF_HiddenVars(FinishSome(p))
NoFinishFairSpec ==
    /\ Init /\ [][Next]_HiddenVars
    /\ \A p \in HCorrect : WF_HiddenVars(StartBroadcast(p))
    /\ \A p, sender \in HCorrect, r \in HRound, v \in HBit :
         WF_HiddenVars(ReceiveCorrectBV(p, sender, r, v))
    /\ \A p \in HCorrect, v \in HBit :
         /\ WF_HiddenVars(Rebroadcast(p, v))
         /\ WF_HiddenVars(Deliver(p, v))
    /\ \A p \in HCorrect : WF_HiddenVars(SendAux(p))
    /\ \A p, sender \in HCorrect, r \in HRound :
         WF_HiddenVars(ReceiveCorrectAux(p, sender, r))

EventuallyDecision == <>(\A p \in HCorrect : decision[p] # None)
HGoodRound(r) ==
    \A p \in HCorrect : firstDelivered[p][r] = HParity(r)
HUniformDelivery ==
    \A p, q \in HCorrect, r \in HRound, v \in HBit :
      v \in contestants[p][r]
        ~> (v \in contestants[q][r]
              \/ round[q] > r
              \/ stage[q] = "terminal")
HGoodRoundProgress ==
    \A r \in 0..(MaxRound - 2) :
      HGoodRound(r) ~> (\A p \in HCorrect : decision[p] # None)
HRequiredLiveness == HUniformDelivery /\ HGoodRoundProgress

=============================================================================
