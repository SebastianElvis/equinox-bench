-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, Naturals, Sequences, FiniteSets

HiddenVars ==
  <<phase, top, bottom, capacity, slots, contents, pending, result,
    savedTop, savedBottom, savedItem, pushes, pops, steals, begunSteals,
    grown, growthTop>>

HiddenTypeOK == TypeOK

HiddenIndexShape ==
  /\ top <= bottom + 1
  /\ IF phase[Owner] = "popClaim"
        THEN IF top <= bottom
             THEN Len(contents) = bottom - top + 1
             ELSE /\ top = bottom + 1
                  /\ contents = <<>>
        ELSE /\ top <= bottom
             /\ Len(contents) = bottom - top

HiddenStorage ==
  /\ Len(contents) < capacity
  /\ \A i \in 1..Len(contents) :
       contents[i] = slots[(top + i - 1) % capacity]
  /\ (capacity = MaxCapacity) <=> grown
  /\ ~grown => growthTop = 0

HiddenControl ==
  /\ (pending \in Item) <=> phase[Owner] \in {"pushReady", "pushPublish"}
  /\ \A p \in Proc \ {Owner} :
       /\ phase[p] \notin {"pushReady", "pushPublish", "popRead",
                           "popClaim", "popFinish"}
       /\ phase[p] \in {"stealItem", "stealClaim"} =>
            savedTop[p] < savedBottom[p]

HiddenSafety ==
  /\ HiddenTypeOK
  /\ HiddenIndexShape
  /\ HiddenStorage
  /\ HiddenControl

ReachWrittenUnpublished ==
  /\ phase[Owner] = "pushPublish"
  /\ pending \in Item
  /\ Len(contents) = bottom - top

ReachPublished == pushes > 0 /\ Len(contents) > 0
ReachGrown == grown
ReachStealRead == \E p \in Proc \ {Owner} : phase[p] = "stealClaim"
ReachStealSuccess == \E p \in Proc \ {Owner} : result[p] \in Item
ReachMultiPop ==
  /\ phase[Owner] = "popClaim"
  /\ top < bottom
ReachOwnerLastWin ==
  /\ phase[Owner] = "popFinish"
  /\ result[Owner] \in Item
  /\ top = bottom
ReachThiefWinsLast ==
  /\ phase[Owner] = "popClaim"
  /\ top = bottom + 1
  /\ contents = <<>>
  /\ \E p \in Proc \ {Owner} : result[p] \in Item
ReachOwnerLostLast ==
  /\ phase[Owner] = "popFinish"
  /\ result[Owner] = Empty
  /\ top = bottom
ReachWrappedGrowth ==
  /\ grown
  /\ growthTop >= InitialCapacity
  /\ Len(contents) = 1
  /\ contents[1] = slots[top % MaxCapacity]
ReachTwoThievesActive ==
  Cardinality({p \in Proc \ {Owner} : phase[p] # "idle"}) >= 2

NoWrittenUnpublished == ~ReachWrittenUnpublished
NoPublished == ~ReachPublished
NoGrown == ~ReachGrown
NoStealRead == ~ReachStealRead
NoStealSuccess == ~ReachStealSuccess
NoMultiPop == ~ReachMultiPop
NoOwnerLastWin == ~ReachOwnerLastWin
NoThiefWinsLast == ~ReachThiefWinsLast
NoOwnerLostLast == ~ReachOwnerLostLast
NoWrappedGrowth == ~ReachWrappedGrowth
NoTwoThievesActive == ~ReachTwoThievesActive

OwnerContinuation ==
  WriteBottom \/ PublishBottom \/ ReadPop \/ ClaimPop \/ FinishPop
ThiefReadSystem ==
  \E p \in Proc \ {Owner} :
    ReadStealTop(p) \/ ReadStealBottom(p) \/ ReadStealItem(p)
ThiefClaimSystem ==
  \E p \in Proc \ {Owner} : ClaimSteal(p)
ThiefFinishSystem ==
  \E p \in Proc \ {Owner} : FinishSteal(p)

FairSpec ==
  /\ Init
  /\ [][Next]_HiddenVars
  /\ WF_HiddenVars(OwnerContinuation)
  /\ WF_HiddenVars(ThiefReadSystem)
  /\ WF_HiddenVars(ThiefClaimSystem)
  /\ WF_HiddenVars(ThiefFinishSystem)

UnfairSpec == Init /\ [][Next]_HiddenVars

NoOwnerClaimSpec ==
  /\ Init
  /\ [][Next]_HiddenVars
  /\ WF_HiddenVars(WriteBottom \/ PublishBottom \/ ReadPop \/ FinishPop)
  /\ WF_HiddenVars(ThiefReadSystem)
  /\ WF_HiddenVars(ThiefClaimSystem)
  /\ WF_HiddenVars(ThiefFinishSystem)

NoThiefClaimSpec ==
  /\ Init
  /\ [][Next]_HiddenVars
  /\ WF_HiddenVars(OwnerContinuation)
  /\ WF_HiddenVars(ThiefReadSystem)
  /\ WF_HiddenVars(ThiefFinishSystem)

HiddenStarted == \E p \in Proc : phase[p] # "idle"
HiddenAllIdle == \A p \in Proc : phase[p] = "idle"
HiddenLiveness == HiddenStarted ~> HiddenAllIdle

=============================================================================
