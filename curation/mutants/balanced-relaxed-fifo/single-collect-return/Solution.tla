---------------------------- MODULE Solution ----------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANTS QueueCount, MaxItem
VARIABLES queues, enqCount, deqCount, itemState, stamp, nextStamp,
          dequeueOrder, rankAtRemoval, mode, cursor, versionSnapshot,
          emptyReturns

vars == <<queues, enqCount, deqCount, itemState, stamp, nextStamp,
          dequeueOrder, rankAtRemoval, mode, cursor, versionSnapshot,
          emptyReturns>>

Queue == 0..(QueueCount - 1)
Item == 1..MaxItem
ItemState == {"fresh", "queued", "removed"}
Mode == {"ready", "collect", "validate"}

ModelOK ==
    /\ QueueCount \in Nat
    /\ QueueCount >= 2
    /\ MaxItem \in Nat \ {0}

InSeq(s, x) == \E i \in 1..Len(s) : s[i] = x
Occurrences(x) ==
    Cardinality({
        loc \in Queue \X (1..MaxItem) :
            loc[2] <= Len(queues[loc[1]])
            /\ queues[loc[1]][loc[2]] = x
    })
OlderQueued(x) ==
    {y \in Item : itemState[y] = "queued" /\ stamp[y] < stamp[x]}
ChoiceOK(a, b, q, counts) ==
    /\ a \in Queue
    /\ b \in Queue
    /\ q \in {a, b}
    /\ counts[q] <= counts[a]
    /\ counts[q] <= counts[b]

TypeOK ==
    /\ ModelOK
    /\ queues \in [Queue -> Seq(Item)]
    /\ \A q \in Queue : Len(queues[q]) <= MaxItem
    /\ enqCount \in [Queue -> 0..MaxItem]
    /\ deqCount \in [Queue -> 0..MaxItem]
    /\ itemState \in [Item -> ItemState]
    /\ stamp \in [Item -> 0..MaxItem]
    /\ nextStamp \in 1..(MaxItem + 1)
    /\ dequeueOrder \in Seq(Item)
    /\ Len(dequeueOrder) <= MaxItem
    /\ rankAtRemoval \in [Item -> 0..MaxItem]
    /\ mode \in Mode
    /\ cursor \in Queue
    /\ versionSnapshot \in [Queue -> 0..MaxItem]
    /\ emptyReturns \in 0..MaxItem

Init ==
    /\ ModelOK
    /\ queues = [q \in Queue |-> <<>>]
    /\ enqCount = [q \in Queue |-> 0]
    /\ deqCount = [q \in Queue |-> 0]
    /\ itemState = [x \in Item |-> "fresh"]
    /\ stamp = [x \in Item |-> 0]
    /\ nextStamp = 1
    /\ dequeueOrder = <<>>
    /\ rankAtRemoval = [x \in Item |-> 0]
    /\ mode = "ready"
    /\ cursor = 0
    /\ versionSnapshot = [q \in Queue |-> 0]
    /\ emptyReturns = 0

Enqueue(a, b, q, item) ==
    /\ item \in Item
    /\ itemState[item] = "fresh"
    /\ ChoiceOK(a, b, q, enqCount)
    /\ queues' = [queues EXCEPT ![q] = Append(@, item)]
    /\ enqCount' = [enqCount EXCEPT ![q] = @ + 1]
    /\ itemState' = [itemState EXCEPT ![item] = "queued"]
    /\ stamp' = [stamp EXCEPT ![item] = nextStamp]
    /\ nextStamp' = nextStamp + 1
    /\ UNCHANGED <<deqCount, dequeueOrder, rankAtRemoval, mode, cursor,
                   versionSnapshot, emptyReturns>>

StartDequeue(a, b, q) ==
    /\ mode = "ready"
    /\ ChoiceOK(a, b, q, deqCount)
    /\ IF Len(queues[q]) > 0
          THEN LET item == Head(queues[q]) IN
               /\ queues' = [queues EXCEPT ![q] = Tail(@)]
               /\ deqCount' = [deqCount EXCEPT ![q] = @ + 1]
               /\ itemState' = [itemState EXCEPT ![item] = "removed"]
               /\ dequeueOrder' = Append(dequeueOrder, item)
               /\ rankAtRemoval' =
                    [rankAtRemoval EXCEPT ![item] = Cardinality(OlderQueued(item))]
               /\ UNCHANGED <<mode, cursor, versionSnapshot, emptyReturns>>
          ELSE /\ mode' = "collect"
               /\ cursor' = 0
               /\ UNCHANGED <<queues, deqCount, itemState, dequeueOrder,
                              rankAtRemoval, versionSnapshot, emptyReturns>>
    /\ UNCHANGED <<enqCount, stamp, nextStamp>>

CollectStep(q) ==
    /\ mode = "collect"
    /\ q = cursor
    /\ versionSnapshot' = [versionSnapshot EXCEPT ![q] = enqCount[q]]
    /\ IF Len(queues[q]) > 0
          THEN LET item == Head(queues[q]) IN
               /\ queues' = [queues EXCEPT ![q] = Tail(@)]
               /\ deqCount' = [deqCount EXCEPT ![q] = @ + 1]
               /\ itemState' = [itemState EXCEPT ![item] = "removed"]
               /\ dequeueOrder' = Append(dequeueOrder, item)
               /\ rankAtRemoval' =
                    [rankAtRemoval EXCEPT ![item] = Cardinality(OlderQueued(item))]
               /\ mode' = "ready"
               /\ cursor' = 0
               /\ UNCHANGED emptyReturns
          ELSE /\ IF q = QueueCount - 1
                     THEN /\ emptyReturns < MaxItem
                          /\ mode' = "ready"
                          /\ cursor' = 0
                          /\ emptyReturns' = emptyReturns + 1
                     ELSE /\ mode' = "collect"
                          /\ cursor' = q + 1
                          /\ UNCHANGED emptyReturns
               /\ UNCHANGED <<queues, deqCount, itemState, dequeueOrder,
                              rankAtRemoval>>
    /\ UNCHANGED <<enqCount, stamp, nextStamp>>

ValidateStep(q) ==
    /\ mode = "validate"
    /\ q = cursor
    /\ IF enqCount[q] # versionSnapshot[q]
          THEN /\ mode' = "collect"
               /\ cursor' = 0
               /\ UNCHANGED emptyReturns
          ELSE IF q = QueueCount - 1
                  THEN /\ emptyReturns < MaxItem
                       /\ mode' = "ready"
                       /\ cursor' = 0
                       /\ emptyReturns' = emptyReturns + 1
                  ELSE /\ mode' = "validate"
                       /\ cursor' = q + 1
                       /\ UNCHANGED emptyReturns
    /\ UNCHANGED <<queues, enqCount, deqCount, itemState, stamp, nextStamp,
                   dequeueOrder, rankAtRemoval, versionSnapshot>>

Next ==
    \/ \E a, b, q \in Queue, item \in Item : Enqueue(a, b, q, item)
    \/ \E a, b, q \in Queue : StartDequeue(a, b, q)
    \/ \E q \in Queue : CollectStep(q)
    \/ \E q \in Queue : ValidateStep(q)

QueueOrderOK ==
    \A q \in Queue :
        \A i, j \in 1..Len(queues[q]) :
            i < j => stamp[queues[q][i]] < stamp[queues[q][j]]

LifecycleOK ==
    /\ \A x \in Item :
          /\ (itemState[x] = "queued") <=> (Occurrences(x) = 1)
          /\ (itemState[x] = "fresh") => (stamp[x] = 0)
          /\ (itemState[x] # "fresh") => (stamp[x] \in 1..MaxItem)
          /\ (itemState[x] = "removed") <=> InSeq(dequeueOrder, x)
          /\ (itemState[x] # "removed") => rankAtRemoval[x] = 0
          /\ (itemState[x] = "removed") => rankAtRemoval[x] < stamp[x]
    /\ \A x, y \in Item :
          (x # y /\ stamp[x] # 0 /\ stamp[y] # 0) => stamp[x] # stamp[y]
    /\ \A i, j \in 1..Len(dequeueOrder) :
          i # j => dequeueOrder[i] # dequeueOrder[j]

CountOK ==
    /\ nextStamp = 1 + Cardinality({x \in Item : itemState[x] # "fresh"})
    /\ \A q \in Queue : enqCount[q] = deqCount[q] + Len(queues[q])

Safety ==
    /\ TypeOK
    /\ QueueOrderOK
    /\ LifecycleOK
    /\ CountOK

Liveness == TRUE
Spec == Init /\ [][Next]_vars
StateConstraint == TypeOK
Symmetry == { [x \in (Queue \cup Item) |-> x] }

=============================================================================
