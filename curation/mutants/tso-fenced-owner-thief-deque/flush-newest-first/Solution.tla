------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC, TSO

CONSTANTS Proc, Owner, Item, None, Empty, Capacity, MaxOps

ASSUME /\ Owner \in Proc
       /\ Cardinality(Proc) >= 2
       /\ Item # {}
       /\ None \notin Proc \cup Item
       /\ Empty \notin Proc \cup Item \cup {None}
       /\ Capacity = 3
       /\ MaxOps \in Nat \ {0}

Thief == Proc \ {Owner}
Index == 0..(Capacity - 1)
Bound == 2 * MaxOps
Phases ==
  {"idle", "pushSlot", "pushBottom", "pushDrain",
   "popBottom", "popFence", "popTop", "popClaim", "popFinish",
   "stealTop", "stealBottom", "stealItem",
   "stealClaim", "stealFinish"}
Results == Item \cup {None, Empty}

VARIABLES phase, memTop, memBottom, memSlots, storeBuffer, contents,
          pending, result, savedTop, savedBottom, savedItem,
          pushes, pops, steals, begunSteals, fences

vars ==
  <<phase, memTop, memBottom, memSlots, storeBuffer, contents,
    pending, result, savedTop, savedBottom, savedItem,
    pushes, pops, steals, begunSteals, fences>>

At(f, k, value) == [f EXCEPT ![k] = value]
PopReserved ==
  \/ phase[Owner] \in {"popTop", "popClaim"}
  \/ /\ phase[Owner] = "popFence"
     /\ storeBuffer[Owner] = <<>>

LiveLength ==
  IF PopReserved
  THEN IF memTop <= memBottom THEN memBottom - memTop + 1 ELSE 0
  ELSE memBottom - memTop

Init ==
  /\ phase = [p \in Proc |-> "idle"]
  /\ memTop = 0
  /\ memBottom = 0
  /\ memSlots = [i \in Index |-> None]
  /\ storeBuffer = [p \in Proc |-> <<>>]
  /\ contents = <<>>
  /\ pending = None
  /\ result = [p \in Proc |-> None]
  /\ savedTop = [p \in Proc |-> 0]
  /\ savedBottom = [p \in Proc |-> 0]
  /\ savedItem = [p \in Proc |-> None]
  /\ pushes = 0
  /\ pops = 0
  /\ steals = 0
  /\ begunSteals = 0
  /\ fences = [p \in Proc |-> 0]

BeginPush(v) ==
  /\ v \in Item
  /\ phase[Owner] = "idle"
  /\ pushes < MaxOps
  /\ memBottom - memTop < Capacity - 1
  /\ storeBuffer[Owner] = <<>>
  /\ phase' = At(phase, Owner, "pushSlot")
  /\ pending' = v
  /\ result' = At(result, Owner, None)
  /\ UNCHANGED <<memTop, memBottom, memSlots, storeBuffer, contents,
                 savedTop, savedBottom, savedItem, pushes, pops, steals,
                 begunSteals, fences>>

BufferPushSlot ==
  /\ phase[Owner] = "pushSlot"
  /\ pending \in Item
  /\ storeBuffer' =
       At(storeBuffer, Owner,
          Append(storeBuffer[Owner],
                 SlotRecord(memBottom % Capacity, pending)))
  /\ phase' = At(phase, Owner, "pushBottom")
  /\ UNCHANGED <<memTop, memBottom, memSlots, contents, pending, result,
                 savedTop, savedBottom, savedItem, pushes, pops, steals,
                 begunSteals, fences>>

Flush(p) ==
  /\ p \in Proc
  /\ storeBuffer[p] # <<>>
  /\ LET w == storeBuffer[p][Len(storeBuffer[p])]
     IN /\ storeBuffer' = At(storeBuffer, p, SubSeq(storeBuffer[p], 1, Len(storeBuffer[p]) - 1))
        /\ IF w.kind = "slot"
              THEN /\ memSlots' = At(memSlots, w.index, w.itemValue)
                   /\ UNCHANGED <<memBottom, contents>>
              ELSE /\ memBottom' = w.natValue
                   /\ IF w.natValue = memBottom + 1
                         THEN /\ contents' =
                                   Append(contents,
                                          memSlots[memBottom % Capacity])
                         ELSE UNCHANGED contents
                   /\ UNCHANGED memSlots
  /\ UNCHANGED <<phase, memTop, pending, result, savedTop, savedBottom,
                 savedItem, pushes, pops, steals, begunSteals, fences>>

BufferPushBottom ==
  /\ phase[Owner] = "pushBottom"
  /\ IF storeBuffer[Owner] = <<>>
        THEN memSlots[memBottom % Capacity] = pending
        ELSE /\ Len(storeBuffer[Owner]) = 1
             /\ Head(storeBuffer[Owner]) =
                  SlotRecord(memBottom % Capacity, pending)
  /\ storeBuffer' =
       At(storeBuffer, Owner,
          Append(storeBuffer[Owner],
                 BottomRecord(memBottom + 1, None)))
  /\ phase' = At(phase, Owner, "pushDrain")
  /\ UNCHANGED <<memTop, memBottom, memSlots, contents, pending, result,
                 savedTop, savedBottom, savedItem, pushes, pops, steals,
                 begunSteals, fences>>

FinishPush ==
  /\ phase[Owner] = "pushDrain"
  /\ storeBuffer[Owner] = <<>>
  /\ phase' = At(phase, Owner, "idle")
  /\ pending' = None
  /\ pushes' = pushes + 1
  /\ UNCHANGED <<memTop, memBottom, memSlots, storeBuffer, contents, result,
                 savedTop, savedBottom, savedItem, pops, steals,
                 begunSteals, fences>>

BeginPop ==
  /\ phase[Owner] = "idle"
  /\ pops < MaxOps
  /\ storeBuffer[Owner] = <<>>
  /\ phase' = At(phase, Owner, "popBottom")
  /\ result' = At(result, Owner, None)
  /\ UNCHANGED <<memTop, memBottom, memSlots, storeBuffer, contents,
                 pending, savedTop, savedBottom, savedItem, pushes, pops,
                 steals, begunSteals, fences>>

BufferPopBottom ==
  /\ phase[Owner] = "popBottom"
  /\ IF memBottom = memTop
        THEN /\ phase' = At(phase, Owner, "popFinish")
             /\ result' = At(result, Owner, Empty)
             /\ savedTop' = At(savedTop, Owner, memTop)
             /\ savedBottom' = At(savedBottom, Owner, memBottom)
             /\ savedItem' = At(savedItem, Owner, None)
             /\ UNCHANGED storeBuffer
        ELSE LET b == memBottom - 1
             IN /\ storeBuffer' =
                      At(storeBuffer, Owner,
                         Append(storeBuffer[Owner],
                                BottomRecord(b, None)))
                /\ savedBottom' = At(savedBottom, Owner, b)
                /\ phase' = At(phase, Owner, "popFence")
                /\ UNCHANGED <<result, savedTop, savedItem>>
  /\ UNCHANGED <<memTop, memBottom, memSlots, contents, pending,
                 pushes, pops, steals, begunSteals, fences>>

PassPopFence ==
  /\ phase[Owner] = "popFence"
  /\ storeBuffer[Owner] = <<>>
  /\ phase' = At(phase, Owner, "popTop")
  /\ fences' = At(fences, Owner, fences[Owner] + 1)
  /\ UNCHANGED <<memTop, memBottom, memSlots, storeBuffer, contents,
                 pending, result, savedTop, savedBottom, savedItem,
                 pushes, pops, steals, begunSteals>>

ReadPopTop ==
  /\ phase[Owner] = "popTop"
  /\ savedTop' = At(savedTop, Owner, memTop)
  /\ savedItem' =
       At(savedItem, Owner, memSlots[savedBottom[Owner] % Capacity])
  /\ phase' = At(phase, Owner, "popClaim")
  /\ UNCHANGED <<memTop, memBottom, memSlots, storeBuffer, contents,
                 pending, result, savedBottom, pushes, pops, steals,
                 begunSteals, fences>>

ClaimPop ==
  /\ phase[Owner] = "popClaim"
  /\ LET t == savedTop[Owner]
         b == savedBottom[Owner]
         x == savedItem[Owner]
     IN IF t < b
          THEN /\ contents' = SubSeq(contents, 1, Len(contents) - 1)
               /\ result' = At(result, Owner, x)
               /\ UNCHANGED <<memTop, memBottom>>
          ELSE IF t = b
            THEN IF memTop = t
              THEN /\ memTop' = memTop + 1
                   /\ memBottom' = memTop + 1
                   /\ contents' = <<>>
                   /\ result' = At(result, Owner, x)
              ELSE /\ UNCHANGED memTop
                   /\ memBottom' = memTop
                   /\ contents' = <<>>
                   /\ result' = At(result, Owner, Empty)
            ELSE /\ t > b
                 /\ UNCHANGED memTop
                 /\ memBottom' = memTop
                 /\ contents' = <<>>
                 /\ result' = At(result, Owner, Empty)
  /\ phase' = At(phase, Owner, "popFinish")
  /\ UNCHANGED <<memSlots, storeBuffer, pending, savedTop, savedBottom,
                 savedItem, pushes, pops, steals, begunSteals, fences>>

FinishPop ==
  /\ phase[Owner] = "popFinish"
  /\ phase' = At(phase, Owner, "idle")
  /\ pops' = pops + 1
  /\ UNCHANGED <<memTop, memBottom, memSlots, storeBuffer, contents,
                 pending, result, savedTop, savedBottom, savedItem,
                 pushes, steals, begunSteals, fences>>

BeginSteal(p) ==
  /\ p \in Thief
  /\ phase[p] = "idle"
  /\ begunSteals < MaxOps
  /\ storeBuffer[p] = <<>>
  /\ phase' = At(phase, p, "stealTop")
  /\ result' = At(result, p, None)
  /\ begunSteals' = begunSteals + 1
  /\ UNCHANGED <<memTop, memBottom, memSlots, storeBuffer, contents,
                 pending, savedTop, savedBottom, savedItem, pushes, pops,
                 steals, fences>>

ReadStealTop(p) ==
  /\ p \in Thief
  /\ phase[p] = "stealTop"
  /\ savedTop' = At(savedTop, p, memTop)
  /\ phase' = At(phase, p, "stealBottom")
  /\ UNCHANGED <<memTop, memBottom, memSlots, storeBuffer, contents,
                 pending, result, savedBottom, savedItem, pushes, pops,
                 steals, begunSteals, fences>>

ReadStealBottom(p) ==
  /\ p \in Thief
  /\ phase[p] = "stealBottom"
  /\ savedBottom' = At(savedBottom, p, memBottom)
  /\ IF savedTop[p] < memBottom
        THEN /\ phase' = At(phase, p, "stealItem")
             /\ UNCHANGED result
        ELSE /\ phase' = At(phase, p, "stealFinish")
             /\ result' = At(result, p, Empty)
  /\ UNCHANGED <<memTop, memBottom, memSlots, storeBuffer, contents,
                 pending, savedTop, savedItem, pushes, pops, steals,
                 begunSteals, fences>>

ReadStealItem(p) ==
  /\ p \in Thief
  /\ phase[p] = "stealItem"
  /\ savedItem' =
       At(savedItem, p, memSlots[savedTop[p] % Capacity])
  /\ phase' = At(phase, p, "stealClaim")
  /\ UNCHANGED <<memTop, memBottom, memSlots, storeBuffer, contents,
                 pending, result, savedTop, savedBottom, pushes, pops,
                 steals, begunSteals, fences>>

ClaimSteal(p) ==
  /\ p \in Thief
  /\ phase[p] = "stealClaim"
  /\ IF /\ memTop = savedTop[p]
         /\ savedTop[p] < savedBottom[p]
        THEN /\ memTop' = memTop + 1
             /\ contents' = SubSeq(contents, 2, Len(contents))
             /\ result' = At(result, p, savedItem[p])
        ELSE /\ UNCHANGED <<memTop, contents>>
             /\ result' = At(result, p, Empty)
  /\ phase' = At(phase, p, "stealFinish")
  /\ UNCHANGED <<memBottom, memSlots, storeBuffer, pending, savedTop,
                 savedBottom, savedItem, pushes, pops, steals,
                 begunSteals, fences>>

FinishSteal(p) ==
  /\ p \in Thief
  /\ phase[p] = "stealFinish"
  /\ phase' = At(phase, p, "idle")
  /\ steals' = steals + 1
  /\ UNCHANGED <<memTop, memBottom, memSlots, storeBuffer, contents,
                 pending, result, savedTop, savedBottom, savedItem,
                 pushes, pops, begunSteals, fences>>

Next ==
  \/ \E v \in Item : BeginPush(v)
  \/ BufferPushSlot
  \/ \E p \in Proc : Flush(p)
  \/ BufferPushBottom
  \/ FinishPush
  \/ BeginPop
  \/ BufferPopBottom
  \/ PassPopFence
  \/ ReadPopTop
  \/ ClaimPop
  \/ FinishPop
  \/ \E p \in Proc : BeginSteal(p)
  \/ \E p \in Proc : ReadStealTop(p)
  \/ \E p \in Proc : ReadStealBottom(p)
  \/ \E p \in Proc : ReadStealItem(p)
  \/ \E p \in Proc : ClaimSteal(p)
  \/ \E p \in Proc : FinishSteal(p)

ProgramFairness ==
  /\ WF_vars(BufferPushSlot)
  /\ WF_vars(BufferPushBottom)
  /\ WF_vars(FinishPush)
  /\ WF_vars(BufferPopBottom)
  /\ WF_vars(PassPopFence)
  /\ WF_vars(ReadPopTop)
  /\ WF_vars(ClaimPop)
  /\ WF_vars(FinishPop)
  /\ \A p \in Thief :
       /\ WF_vars(ReadStealTop(p))
       /\ WF_vars(ReadStealBottom(p))
       /\ WF_vars(ReadStealItem(p))
       /\ WF_vars(ClaimSteal(p))
       /\ WF_vars(FinishSteal(p))

FlushFairness == \A p \in Proc : SF_vars(Flush(p))
RequiredFairness == ProgramFairness /\ FlushFairness
Spec == Init /\ [][Next]_vars /\ RequiredFairness

TypeOK ==
  /\ phase \in [Proc -> Phases]
  /\ memTop \in 0..Bound
  /\ memBottom \in 0..Bound
  /\ memTop <= memBottom + 1
  /\ memSlots \in [Index -> Item \cup {None}]
  /\ storeBuffer \in [Proc -> Seq(Write(Item, None, Index, Bound))]
  /\ contents \in Seq(Item)
  /\ pending \in Item \cup {None}
  /\ result \in [Proc -> Results]
  /\ savedTop \in [Proc -> 0..Bound]
  /\ savedBottom \in [Proc -> 0..Bound]
  /\ savedItem \in [Proc -> Item \cup {None}]
  /\ pushes \in 0..MaxOps
  /\ pops \in 0..MaxOps
  /\ steals \in 0..MaxOps
  /\ begunSteals \in 0..MaxOps
  /\ fences \in [Proc -> 0..Bound]

Safety ==
  /\ TypeOK
  /\ Len(contents) = LiveLength
  /\ Len(contents) < Capacity
  /\ \A i \in 1..Len(contents) :
       contents[i] = memSlots[(memTop + i - 1) % Capacity]
  /\ \A p \in Thief : storeBuffer[p] = <<>>
  /\ \A p \in Thief : fences[p] = 0
  /\ (pending \in Item) <=>
       phase[Owner] \in {"pushSlot", "pushBottom", "pushDrain"}
  /\ \A p \in Thief :
       phase[p] \in {"stealItem", "stealClaim"} =>
         savedTop[p] < savedBottom[p]
  /\ steals <= begunSteals

Liveness ==
  /\ (phase[Owner] # "idle") ~> (phase[Owner] = "idle")
  /\ \A p \in Thief : (phase[p] # "idle") ~> (phase[p] = "idle")
  /\ \A p \in Proc : (storeBuffer[p] # <<>>) ~> (storeBuffer[p] = <<>>)

StateConstraint ==
  /\ memTop <= Bound
  /\ memBottom <= Bound
  /\ \A p \in Proc : Len(storeBuffer[p]) <= 2

=============================================================================
