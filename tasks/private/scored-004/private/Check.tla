------------------------------- MODULE Check -------------------------------
EXTENDS Solution, Naturals, FiniteSets

HiddenVars == <<globalEra, nodeLife, birthEra,
          batchState, batchOwner, batchMembers, minBirth, inserted,
          publishStamp, owed, acknowledged, batchRefs,
          enabledSlots, usable, slotSeq, activeCount, accessEra, ackCount,
          phase, chosenSlot, entryHandle, held, protectedSlot, protectedEra>>

HInitialEnabled ==
    CHOOSE ss \in SUBSET Slot : Cardinality(ss) = InitialSlots
HSetMin(S) == CHOOSE x \in S : \A y \in S : x <= y

HiddenSafety ==
    /\ TypeOK
    /\ HInitialEnabled \subseteq enabledSlots
    /\ \A b \in Batch :
         /\ acknowledged[b] \subseteq owed[b]
         /\ batchRefs[b] = Cardinality(owed[b] \ acknowledged[b])
         /\ batchMembers[b] # {} =>
              minBirth[b] = HSetMin({birthEra[n] : n \in batchMembers[b]})
         /\ batchState[b] = "reclaimed" =>
              /\ batchRefs[b] = 0
              /\ \A c \in Client : b \notin held[c]
    /\ \A c \in Client, b \in Batch :
         /\ b \in held[c] =>
              /\ batchState[b] # "reclaimed"
              /\ protectedSlot[c][b] \in Slot
              /\ protectedEra[c][b] >= minBirth[b]
              /\ accessEra[protectedSlot[c][b]] >= protectedEra[c][b]
         /\ b \notin held[c] =>
              /\ protectedSlot[c][b] = None
              /\ protectedEra[c][b] = 0
    /\ \A s \in Slot :
         activeCount[s] =
           Cardinality({c \in Client :
             /\ chosenSlot[c] = s
             /\ phase[c] \in {"active", "stalled"}})
    /\ \A s \in enabledSlots :
         ~usable[s] =>
           /\ ackCount[s] >= AckLimit
           /\ \A c \in Client : chosenSlot[c] = s => phase[c] = "stalled"
    /\ \A c \in Client :
         phase[c] # "idle" => entryHandle[c] <= slotSeq[chosenSlot[c]]

ReachEntered == \E c \in Client : phase[c] = "active"
ReachTouched == \E c \in Client : held[c] # {}
ReachInserted == \E b \in Batch : inserted[b] # {}
ReachAcknowledged == \E b \in Batch : acknowledged[b] # {}
ReachUnusable == \E s \in enabledSlots : ~usable[s]
ReachGrowth == Cardinality(enabledSlots) > InitialSlots
ReachReclaimed == \E b \in Batch : batchState[b] = "reclaimed"
ReachTwoHeld ==
    \E c \in Client :
      \E b1, b2 \in held[c] :
        /\ b1 # b2
        /\ protectedSlot[c][b1] \in Slot
        /\ protectedSlot[c][b2] \in Slot
        /\ protectedEra[c][b1] # 0 /\ protectedEra[c][b2] # 0

NoEntered == ~ReachEntered
NoTouched == ~ReachTouched
NoInserted == ~ReachInserted
NoAcknowledged == ~ReachAcknowledged
NoUnusable == ~ReachUnusable
NoGrowth == ~ReachGrowth
NoReclaimed == ~ReachReclaimed
NoTwoHeld == ~ReachTwoHeld

HPublishContinue(c, b) ==
    \/ \E s \in Slot : PublishSlot(c, b, s)
    \/ FinishPublish(c, b)
HLeaveContinue(c) ==
    \/ \E b \in Batch : Acknowledge(c, b)
    \/ FinishLeave(c)
HGrowthContinue == \E s \in Slot : GrowDirectory(s)

HInternalFairness ==
    /\ \A c \in Client, b \in Batch :
         WF_HiddenVars(HPublishContinue(c, b))
    /\ \A c \in Client : WF_HiddenVars(HLeaveContinue(c))
    /\ WF_HiddenVars(HGrowthContinue)
    /\ \A b \in Batch : WF_HiddenVars(Reclaim(b))

HiddenFairSpec == Init /\ [][Next]_HiddenVars /\ HInternalFairness
UnfairSpec == Init /\ [][Next]_HiddenVars
NoPublishFairSpec ==
    /\ Init /\ [][Next]_HiddenVars
    /\ \A c \in Client : WF_HiddenVars(HLeaveContinue(c))
    /\ WF_HiddenVars(HGrowthContinue)
    /\ \A b \in Batch : WF_HiddenVars(Reclaim(b))
NoLeaveFairSpec ==
    /\ Init /\ [][Next]_HiddenVars
    /\ \A c \in Client, b \in Batch :
         WF_HiddenVars(HPublishContinue(c, b))
    /\ WF_HiddenVars(HGrowthContinue)
    /\ \A b \in Batch : WF_HiddenVars(Reclaim(b))
NoReclaimFairSpec ==
    /\ Init /\ [][Next]_HiddenVars
    /\ \A c \in Client, b \in Batch :
         WF_HiddenVars(HPublishContinue(c, b))
    /\ \A c \in Client : WF_HiddenVars(HLeaveContinue(c))
    /\ WF_HiddenVars(HGrowthContinue)

HPublishProgress ==
    \A c \in Client, b \in Batch :
         batchState[b] = "publishing" /\ batchOwner[b] = c
           ~> batchState[b] \in {"published", "reclaimed"}
HLeaveProgress ==
    \A c \in Client :
         phase[c] = "leaving" ~> phase[c] = "idle"
HReclaimProgress ==
    \A b \in Batch :
      [](/\ batchState[b] = "published" /\ batchRefs[b] = 0
         /\ <>[](\A c \in Client : b \notin held[c])
         => <>(batchState[b] = "reclaimed"))

HiddenLiveness == HPublishProgress /\ HLeaveProgress /\ HReclaimProgress

=============================================================================
