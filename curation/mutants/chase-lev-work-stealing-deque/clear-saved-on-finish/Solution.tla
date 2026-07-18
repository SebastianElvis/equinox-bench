------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANTS Proc, Owner, Item, None, Empty, MaxOps, InitialCapacity, MaxCapacity

ASSUME /\ Owner \in Proc
       /\ Cardinality(Proc) >= 2
       /\ Item # {}
       /\ None \notin Proc \cup Item
       /\ Empty \notin Proc \cup Item \cup {None}
       /\ InitialCapacity = 2
       /\ MaxCapacity = 4
       /\ MaxOps \in Nat \ {0}

Phases ==
  {"idle", "pushReady", "pushPublish", "popRead", "popClaim", "popFinish",
   "stealTop", "stealBottom", "stealItem", "stealClaim", "stealFinish"}
Results == Item \cup {None, Empty}
Indices == 0..(MaxCapacity - 1)

VARIABLES phase, top, bottom, capacity, slots, contents,
          pending, result, savedTop, savedBottom, savedItem,
          pushes, pops, steals, grown, growthTop, begunSteals

vars ==
  <<phase, top, bottom, capacity, slots, contents,
    pending, result, savedTop, savedBottom, savedItem,
    pushes, pops, steals, grown, growthTop, begunSteals>>

At(f, i, v) == [f EXCEPT ![i] = v]
LogicalSlot(i) == i % capacity
LiveIndices == top..(bottom - 1)
IdleThieves == {p \in Proc \ {Owner} : phase[p] = "idle"}

Init ==
  /\ phase = [p \in Proc |-> "idle"]
  /\ top = 0
  /\ bottom = 0
  /\ capacity = InitialCapacity
  /\ slots = [i \in Indices |-> None]
  /\ contents = <<>>
  /\ pending = None
  /\ result = [p \in Proc |-> None]
  /\ savedTop = [p \in Proc |-> 0]
  /\ savedBottom = [p \in Proc |-> 0]
  /\ savedItem = [p \in Proc |-> None]
  /\ pushes = 0
  /\ pops = 0
  /\ steals = 0
  /\ grown = FALSE
  /\ growthTop = 0
  /\ begunSteals = 0

BeginPush(v) ==
  /\ v \in Item
  /\ phase[Owner] = "idle"
  /\ pushes < MaxOps
  /\ bottom - top < capacity - 1
  /\ phase' = At(phase, Owner, "pushReady")
  /\ pending' = v
  /\ result' = At(result, Owner, None)
  /\ UNCHANGED <<top, bottom, capacity, slots, contents,
                 savedTop, savedBottom, savedItem, pushes, pops, steals, grown,
                 begunSteals>>
  /\ UNCHANGED growthTop

Grow ==
  /\ phase[Owner] = "idle"
  /\ pushes < MaxOps
  /\ capacity = InitialCapacity
  /\ bottom - top = capacity - 1
  /\ capacity' = MaxCapacity
  /\ slots' =
       [i \in Indices |->
          IF \E j \in LiveIndices : i = j % MaxCapacity
          THEN LET j == CHOOSE k \in LiveIndices : i = k % MaxCapacity
               IN slots[j % capacity]
          ELSE slots[i]]
  /\ grown' = TRUE
  /\ growthTop' = top
  /\ UNCHANGED <<phase, top, bottom, contents, pending, result,
                 savedTop, savedBottom, savedItem, pushes, pops, steals,
                 begunSteals>>

WriteBottom ==
  /\ phase[Owner] = "pushReady"
  /\ slots' = At(slots, LogicalSlot(bottom), pending)
  /\ phase' = At(phase, Owner, "pushPublish")
  /\ UNCHANGED <<top, bottom, capacity, contents, pending, result,
                 savedTop, savedBottom, savedItem, pushes, pops, steals, grown>>
  /\ UNCHANGED begunSteals
  /\ UNCHANGED growthTop

PublishBottom ==
  /\ phase[Owner] = "pushPublish"
  /\ pending \in Item
  /\ bottom' = bottom + 1
  /\ contents' = Append(contents, pending)
  /\ pushes' = pushes + 1
  /\ phase' = At(phase, Owner, "idle")
  /\ pending' = None
  /\ UNCHANGED <<top, capacity, slots, result,
                 savedTop, savedBottom, savedItem, pops, steals, grown>>
  /\ UNCHANGED begunSteals
  /\ UNCHANGED growthTop

BeginPop ==
  /\ phase[Owner] = "idle"
  /\ pops < MaxOps
  /\ phase' = At(phase, Owner, "popRead")
  /\ result' = At(result, Owner, None)
  /\ UNCHANGED <<top, bottom, capacity, slots, contents, pending,
                 savedTop, savedBottom, savedItem, pushes, pops, steals, grown>>
  /\ UNCHANGED begunSteals
  /\ UNCHANGED growthTop

ReadPop ==
  /\ phase[Owner] = "popRead"
  /\ IF bottom = top
        THEN /\ result' = At(result, Owner, Empty)
             /\ savedBottom' = At(savedBottom, Owner, bottom)
             /\ savedTop' = At(savedTop, Owner, top)
             /\ savedItem' = At(savedItem, Owner, None)
             /\ phase' = At(phase, Owner, "popFinish")
             /\ UNCHANGED bottom
        ELSE LET b == bottom - 1 IN
             /\ bottom' = b
             /\ savedBottom' = At(savedBottom, Owner, b)
             /\ savedTop' = At(savedTop, Owner, top)
             /\ savedItem' = At(savedItem, Owner, slots[LogicalSlot(b)])
             /\ phase' = At(phase, Owner, "popClaim")
             /\ result' = At(result, Owner, None)
  /\ UNCHANGED <<top, capacity, slots, contents, pending,
                 pushes, pops, steals, grown>>
  /\ UNCHANGED begunSteals
  /\ UNCHANGED growthTop

ClaimPop ==
  /\ phase[Owner] = "popClaim"
  /\ LET t == top
         b == savedBottom[Owner]
         x == savedItem[Owner]
     IN IF savedTop[Owner] < b
          THEN /\ result' = At(result, Owner, x)
               /\ contents' = SubSeq(contents, 1, Len(contents) - 1)
               /\ phase' = At(phase, Owner, "popFinish")
               /\ UNCHANGED <<top, bottom>>
          ELSE IF t = b
            THEN IF top = savedTop[Owner]
              THEN /\ top' = top + 1
                   /\ bottom' = top + 1
                   /\ result' = At(result, Owner, x)
                   /\ contents' = <<>>
                   /\ phase' = At(phase, Owner, "popFinish")
              ELSE /\ bottom' = top
                   /\ result' = At(result, Owner, Empty)
                   /\ contents' = <<>>
                   /\ phase' = At(phase, Owner, "popFinish")
                   /\ UNCHANGED top
            ELSE /\ bottom' = top
                 /\ result' = At(result, Owner, Empty)
                 /\ contents' = <<>>
                 /\ phase' = At(phase, Owner, "popFinish")
                 /\ UNCHANGED top
  /\ UNCHANGED <<capacity, slots, pending, savedTop, savedBottom,
                 savedItem, pushes, pops, steals, grown>>
  /\ UNCHANGED begunSteals
  /\ UNCHANGED growthTop

FinishPop ==
  /\ phase[Owner] = "popFinish"
  /\ pending = None
  /\ result[Owner] \in Item \cup {Empty}
  /\ phase' = At(phase, Owner, "idle")
  /\ pops' = pops + 1
  /\ UNCHANGED <<top, bottom, capacity, slots, contents, pending, result,
                 savedTop, savedBottom, savedItem, pushes, steals, grown>>
  /\ UNCHANGED begunSteals
  /\ UNCHANGED growthTop

BeginSteal(p) ==
  /\ p \in Proc \ {Owner}
  /\ phase[p] = "idle"
  /\ begunSteals < MaxOps
  /\ phase' = At(phase, p, "stealTop")
  /\ result' = At(result, p, None)
  /\ begunSteals' = begunSteals + 1
  /\ UNCHANGED <<top, bottom, capacity, slots, contents, pending,
                 savedTop, savedBottom, savedItem, pushes, pops, steals, grown>>
  /\ UNCHANGED growthTop

ReadStealTop(p) ==
  /\ p \in Proc \ {Owner}
  /\ phase[p] = "stealTop"
  /\ savedTop' = At(savedTop, p, top)
  /\ phase' = At(phase, p, "stealBottom")
  /\ UNCHANGED <<top, bottom, capacity, slots, contents, pending, result,
                 savedBottom, savedItem, pushes, pops, steals, grown>>
  /\ UNCHANGED begunSteals
  /\ UNCHANGED growthTop

ReadStealBottom(p) ==
  /\ p \in Proc \ {Owner}
  /\ phase[p] = "stealBottom"
  /\ savedBottom' = At(savedBottom, p, bottom)
  /\ IF savedTop[p] < bottom
        THEN /\ phase' = At(phase, p, "stealItem")
             /\ UNCHANGED result
        ELSE /\ phase' = At(phase, p, "stealFinish")
             /\ result' = At(result, p, Empty)
  /\ UNCHANGED <<top, bottom, capacity, slots, contents, pending,
                 savedTop, savedItem, pushes, pops, steals, grown>>
  /\ UNCHANGED begunSteals
  /\ UNCHANGED growthTop

ReadStealItem(p) ==
  /\ p \in Proc \ {Owner}
  /\ phase[p] = "stealItem"
  /\ savedItem' = At(savedItem, p, slots[savedTop[p] % capacity])
  /\ phase' = At(phase, p, "stealClaim")
  /\ UNCHANGED <<top, bottom, capacity, slots, contents, pending, result,
                 savedTop, savedBottom, pushes, pops, steals, grown>>
  /\ UNCHANGED begunSteals
  /\ UNCHANGED growthTop

ClaimSteal(p) ==
  /\ p \in Proc \ {Owner}
  /\ phase[p] = "stealClaim"
  /\ IF /\ savedTop[p] = top
         /\ savedTop[p] < savedBottom[p]
        THEN /\ top' = top + 1
             /\ contents' = SubSeq(contents, 2, Len(contents))
             /\ result' = At(result, p, savedItem[p])
        ELSE /\ UNCHANGED <<top, contents>>
             /\ result' = At(result, p, Empty)
  /\ phase' = At(phase, p, "stealFinish")
  /\ UNCHANGED <<bottom, capacity, slots, pending,
                 savedTop, savedBottom, savedItem, pushes, pops, steals, grown>>
  /\ UNCHANGED begunSteals
  /\ UNCHANGED growthTop

FinishSteal(p) ==
  /\ p \in Proc \ {Owner}
  /\ phase[p] = "stealFinish"
  /\ phase' = At(phase, p, "idle")
  /\ steals' = steals + 1
  /\ savedTop' = At(savedTop, p, 0)
  /\ savedItem' = At(savedItem, p, None)
  /\ UNCHANGED <<top, bottom, capacity, slots, contents, pending, result,
                 savedBottom, pushes, pops, grown>>
  /\ UNCHANGED begunSteals
  /\ UNCHANGED growthTop

Next ==
  \/ \E v \in Item : BeginPush(v)
  \/ Grow
  \/ WriteBottom
  \/ PublishBottom
  \/ BeginPop
  \/ ReadPop
  \/ ClaimPop
  \/ FinishPop
  \/ \E p \in Proc : BeginSteal(p)
  \/ \E p \in Proc : ReadStealTop(p)
  \/ \E p \in Proc : ReadStealBottom(p)
  \/ \E p \in Proc : ReadStealItem(p)
  \/ \E p \in Proc : ClaimSteal(p)
  \/ \E p \in Proc : FinishSteal(p)

Fairness ==
  /\ WF_vars(WriteBottom)
  /\ WF_vars(PublishBottom)
  /\ WF_vars(ReadPop)
  /\ WF_vars(ClaimPop)
  /\ WF_vars(FinishPop)
  /\ \A p \in Proc \ {Owner} :
       /\ WF_vars(ReadStealTop(p))
       /\ WF_vars(ReadStealBottom(p))
       /\ WF_vars(ReadStealItem(p))
       /\ WF_vars(ClaimSteal(p))
       /\ WF_vars(FinishSteal(p))

Spec == Init /\ [][Next]_vars /\ Fairness

TypeOK ==
  /\ phase \in [Proc -> Phases]
  /\ top \in Nat
  /\ bottom \in Nat
  /\ top <= bottom + 1
  /\ capacity \in {InitialCapacity, MaxCapacity}
  /\ slots \in [Indices -> Item \cup {None}]
  /\ contents \in Seq(Item)
  /\ pending \in Item \cup {None}
  /\ result \in [Proc -> Results]
  /\ savedTop \in [Proc -> Nat]
  /\ savedBottom \in [Proc -> Nat]
  /\ savedItem \in [Proc -> Item \cup {None}]
  /\ pushes \in 0..MaxOps
  /\ pops \in 0..MaxOps
  /\ steals \in 0..MaxOps
  /\ grown \in BOOLEAN
  /\ growthTop \in Nat
  /\ begunSteals \in 0..MaxOps

Safety ==
  /\ TypeOK
  /\ IF phase[Owner] = "popClaim"
        THEN IF top <= bottom
             THEN Len(contents) = bottom - top + 1
             ELSE /\ top = bottom + 1
                  /\ contents = <<>>
        ELSE /\ top <= bottom
             /\ Len(contents) = bottom - top
  /\ Len(contents) < capacity
  /\ \A i \in 1..Len(contents) :
       contents[i] = slots[(top + i - 1) % capacity]
  /\ (capacity = MaxCapacity) <=> grown
  /\ ~grown => growthTop = 0
  /\ \A p \in Proc \ {Owner} :
       phase[p] \in {"stealItem", "stealClaim"} => savedTop[p] < savedBottom[p]
  /\ (pending \in Item) <=> phase[Owner] \in {"pushReady", "pushPublish"}
  /\ \A p \in Proc : p # Owner => phase[p] # "pushReady"
  /\ steals <= begunSteals

Liveness ==
  /\ (phase[Owner] # "idle") ~> (phase[Owner] = "idle")
  /\ \A p \in Proc \ {Owner} :
       (phase[p] # "idle") ~> (phase[p] = "idle")

StateConstraint ==
  /\ top <= MaxOps * 2
  /\ bottom <= MaxOps * 2
  /\ growthTop <= MaxOps * 2

=============================================================================
