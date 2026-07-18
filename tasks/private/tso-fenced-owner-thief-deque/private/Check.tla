-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, Naturals, Sequences, FiniteSets, TSO

HiddenVars ==
  <<phase, memTop, memBottom, memSlots, storeBuffer, contents,
    pending, result, savedTop, savedBottom, savedItem,
    pushes, pops, steals, begunSteals, fences>>

HiddenPopReserved ==
  \/ phase[Owner] \in {"popTop", "popClaim"}
  \/ /\ phase[Owner] = "popFence"
     /\ storeBuffer[Owner] = <<>>

HiddenLength ==
  IF HiddenPopReserved
  THEN IF memTop <= memBottom THEN memBottom - memTop + 1 ELSE 0
  ELSE memBottom - memTop

HiddenSafety ==
  /\ TypeOK
  /\ Len(contents) = HiddenLength
  /\ Len(contents) < Capacity
  /\ \A i \in 1..Len(contents) :
       contents[i] = memSlots[(memTop + i - 1) % Capacity]
  /\ \A p \in Proc \ {Owner} : storeBuffer[p] = <<>>
  /\ \A p \in Proc \ {Owner} : fences[p] = 0
  /\ (pending \in Item) <=>
       phase[Owner] \in {"pushSlot", "pushBottom", "pushDrain"}
  /\ \A p \in Proc \ {Owner} :
       phase[p] \in {"stealItem", "stealClaim"} =>
         savedTop[p] < savedBottom[p]
  /\ steals <= begunSteals

ReachSlotBuffered ==
  /\ phase[Owner] = "pushBottom"
  /\ storeBuffer[Owner] # <<>>
  /\ Head(storeBuffer[Owner]).kind = "slot"
  /\ memBottom = 0

ReachSlotVisible ==
  /\ phase[Owner] = "pushBottom"
  /\ storeBuffer[Owner] = <<>>
  /\ memSlots[memBottom % Capacity] \in Item
  /\ memBottom = memTop

ReachBottomBuffered ==
  /\ phase[Owner] = "pushDrain"
  /\ Len(storeBuffer[Owner]) = 2
  /\ storeBuffer[Owner][1].kind = "slot"
  /\ storeBuffer[Owner][2].kind = "bottom"
ReachPublished == Len(contents) > 0 /\ memBottom > memTop
ReachPopDecrement ==
  /\ phase[Owner] = "popFence"
  /\ storeBuffer[Owner] = <<>>
  /\ Len(contents) = memBottom - memTop + 1
ReachPopFence == phase[Owner] = "popTop"
ReachStealClaim ==
  \E p \in Proc \ {Owner} : phase[p] = "stealClaim"
ReachThiefWinsLast ==
  /\ phase[Owner] = "popClaim"
  /\ memTop = memBottom + 1
  /\ contents = <<>>
  /\ \E p \in Proc \ {Owner} : result[p] \in Item
ReachOwnerLostLast ==
  /\ phase[Owner] = "popFinish"
  /\ result[Owner] = Empty
  /\ memTop = memBottom
ReachMultiPop ==
  /\ phase[Owner] = "popFinish"
  /\ result[Owner] \in Item
  /\ Len(contents) = 1
ReachTwoThieves ==
  Cardinality({p \in Proc \ {Owner} : phase[p] # "idle"}) >= 2

NoSlotBuffered == ~ReachSlotBuffered
NoSlotVisible == ~ReachSlotVisible
NoBottomBuffered == ~ReachBottomBuffered
NoPublished == ~ReachPublished
NoPopDecrement == ~ReachPopDecrement
NoPopFence == ~ReachPopFence
NoStealClaim == ~ReachStealClaim
NoThiefWinsLast == ~ReachThiefWinsLast
NoOwnerLostLast == ~ReachOwnerLostLast
NoMultiPop == ~ReachMultiPop
NoTwoThieves == ~ReachTwoThieves

OwnerContinuation ==
  BufferPushSlot \/ BufferPushBottom \/ FinishPush \/
  BufferPopBottom \/ PassPopFence \/ ReadPopTop \/ ClaimPop \/ FinishPop

ThiefContinuation ==
  \E p \in Proc \ {Owner} :
    ReadStealTop(p) \/ ReadStealBottom(p) \/
    ReadStealItem(p) \/ ClaimSteal(p) \/ FinishSteal(p)

FlushSystem == \E p \in Proc : Flush(p)

FairSpec ==
  /\ Init
  /\ [][Next]_HiddenVars
  /\ WF_HiddenVars(OwnerContinuation)
  /\ WF_HiddenVars(ThiefContinuation)
  /\ \A p \in Proc : SF_HiddenVars(Flush(p))

UnfairSpec == Init /\ [][Next]_HiddenVars

NoFlushSpec ==
  /\ Init
  /\ [][Next]_HiddenVars
  /\ WF_HiddenVars(OwnerContinuation)
  /\ WF_HiddenVars(ThiefContinuation)

NoOwnerClaimSpec ==
  /\ Init
  /\ [][Next]_HiddenVars
  /\ WF_HiddenVars(
       BufferPushSlot \/ BufferPushBottom \/ FinishPush \/
       BufferPopBottom \/ PassPopFence \/ ReadPopTop \/ FinishPop)
  /\ WF_HiddenVars(ThiefContinuation)
  /\ \A p \in Proc : SF_HiddenVars(Flush(p))

NoThiefClaimSpec ==
  /\ Init
  /\ [][Next]_HiddenVars
  /\ WF_HiddenVars(OwnerContinuation)
  /\ WF_HiddenVars(
       \E p \in Proc \ {Owner} :
         ReadStealTop(p) \/ ReadStealBottom(p) \/
         ReadStealItem(p) \/ FinishSteal(p))
  /\ \A p \in Proc : SF_HiddenVars(Flush(p))

HiddenStarted == \E p \in Proc : phase[p] # "idle"
HiddenAllIdle == \A p \in Proc : phase[p] = "idle"
HiddenBuffersEmpty == \A p \in Proc : storeBuffer[p] = <<>>
HiddenLiveness ==
  /\ HiddenStarted ~> HiddenAllIdle
  /\ ~HiddenBuffersEmpty ~> HiddenBuffersEmpty

HiddenRequiredFairness ==
  /\ WF_HiddenVars(BufferPushSlot)
  /\ WF_HiddenVars(BufferPushBottom)
  /\ WF_HiddenVars(FinishPush)
  /\ WF_HiddenVars(BufferPopBottom)
  /\ WF_HiddenVars(PassPopFence)
  /\ WF_HiddenVars(ReadPopTop)
  /\ WF_HiddenVars(ClaimPop)
  /\ WF_HiddenVars(FinishPop)
  /\ \A p \in Proc \ {Owner} :
       /\ WF_HiddenVars(ReadStealTop(p))
       /\ WF_HiddenVars(ReadStealBottom(p))
       /\ WF_HiddenVars(ReadStealItem(p))
       /\ WF_HiddenVars(ClaimSteal(p))
       /\ WF_HiddenVars(FinishSteal(p))
  /\ \A p \in Proc : SF_HiddenVars(Flush(p))

=============================================================================
