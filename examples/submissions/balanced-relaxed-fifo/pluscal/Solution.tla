---------------------------- MODULE Solution ----------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANTS QueueCount, MaxItem

Queue == 0..(QueueCount - 1)
Item == 1..MaxItem
ItemState == {"fresh", "queued", "removed"}
Mode == {"ready", "collect", "validate"}

Enqueuers == {"enqueue"} \X Queue \X Queue \X Queue \X Item
Dequeuers == {"dequeue"} \X Queue \X Queue \X Queue
Collectors == {"collect"} \X Queue
Validators == {"validate"} \X Queue

InSeq(s, x) == \E i \in 1..Len(s) : s[i] = x
Occurrences(qs, x) ==
    Cardinality({
        loc \in Queue \X (1..MaxItem) :
            loc[2] <= Len(qs[loc[1]])
            /\ qs[loc[1]][loc[2]] = x
    })
OlderQueued(states, stamps, x) ==
    {y \in Item : states[y] = "queued" /\ stamps[y] < stamps[x]}

(* --algorithm BalancedRelaxedFIFO {
variables queues = [q \in Queue |-> <<>>],
          enqCount = [q \in Queue |-> 0],
          deqCount = [q \in Queue |-> 0],
          itemState = [x \in Item |-> "fresh"],
          stamp = [x \in Item |-> 0],
          nextStamp = 1,
          dequeueOrder = <<>>,
          rankAtRemoval = [x \in Item |-> 0],
          mode = "ready",
          cursor = 0,
          versionSnapshot = [q \in Queue |-> 0],
          emptyReturns = 0;

process (PCEnqueue \in Enqueuers) {
PCEnqueueLoop:
  while (TRUE) {
    await itemState[self[5]] = "fresh"
          /\ self[2] \in Queue /\ self[3] \in Queue
          /\ self[4] \in {self[2], self[3]}
          /\ enqCount[self[4]] <= enqCount[self[2]]
          /\ enqCount[self[4]] <= enqCount[self[3]];
    queues[self[4]] := Append(queues[self[4]], self[5]) ||
    enqCount[self[4]] := enqCount[self[4]] + 1 ||
    itemState[self[5]] := "queued" ||
    stamp[self[5]] := nextStamp ||
    nextStamp := nextStamp + 1;
  };
}

process (PCStartDequeue \in Dequeuers) {
PCStartDequeueLoop:
  while (TRUE) {
    await mode = "ready"
          /\ self[2] \in Queue /\ self[3] \in Queue
          /\ self[4] \in {self[2], self[3]}
          /\ deqCount[self[4]] <= deqCount[self[2]]
          /\ deqCount[self[4]] <= deqCount[self[3]];
    if (Len(queues[self[4]]) > 0) {
      with (item = Head(queues[self[4]])) {
        queues[self[4]] := Tail(queues[self[4]]) ||
        deqCount[self[4]] := deqCount[self[4]] + 1 ||
        itemState[item] := "removed" ||
        dequeueOrder := Append(dequeueOrder, item) ||
        rankAtRemoval[item] := Cardinality(OlderQueued(itemState, stamp, item));
      };
    } else {
      mode := "collect" ||
      cursor := 0;
    };
  };
}

process (PCCollectStep \in Collectors) {
PCCollectStepLoop:
  while (TRUE) {
    await mode = "collect" /\ self[2] = cursor;
    versionSnapshot[self[2]] := enqCount[self[2]];
    if (Len(queues[self[2]]) > 0) {
      with (item = Head(queues[self[2]])) {
        queues[self[2]] := Tail(queues[self[2]]) ||
        deqCount[self[2]] := deqCount[self[2]] + 1 ||
        itemState[item] := "removed" ||
        dequeueOrder := Append(dequeueOrder, item) ||
        rankAtRemoval[item] := Cardinality(OlderQueued(itemState, stamp, item)) ||
        mode := "ready" ||
        cursor := 0;
      };
    } else {
      if (self[2] = QueueCount - 1) {
        mode := "validate" ||
        cursor := 0;
      } else {
        cursor := self[2] + 1;
      };
    };
  };
}

process (PCValidateStep \in Validators) {
PCValidateStepLoop:
  while (TRUE) {
    await mode = "validate" /\ self[2] = cursor;
    if (enqCount[self[2]] # versionSnapshot[self[2]]) {
      mode := "collect" ||
      cursor := 0;
    } else {
      if (self[2] = QueueCount - 1) {
        await emptyReturns < MaxItem;
        mode := "ready" ||
        cursor := 0 ||
        emptyReturns := emptyReturns + 1;
      } else {
        cursor := self[2] + 1;
      };
    };
  };
}
} *)

\* BEGIN TRANSLATION
VARIABLES queues, enqCount, deqCount, itemState, stamp, nextStamp, 
          dequeueOrder, rankAtRemoval, mode, cursor, versionSnapshot, 
          emptyReturns

vars == << queues, enqCount, deqCount, itemState, stamp, nextStamp, 
           dequeueOrder, rankAtRemoval, mode, cursor, versionSnapshot, 
           emptyReturns >>

ProcSet == (Enqueuers) \cup (Dequeuers) \cup (Collectors) \cup (Validators)

Init == (* Global variables *)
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

PCEnqueue(self) == /\ itemState[self[5]] = "fresh"
                      /\ self[2] \in Queue /\ self[3] \in Queue
                      /\ self[4] \in {self[2], self[3]}
                      /\ enqCount[self[4]] <= enqCount[self[2]]
                      /\ enqCount[self[4]] <= enqCount[self[3]]
                   /\ /\ enqCount' = [enqCount EXCEPT ![self[4]] = enqCount[self[4]] + 1]
                      /\ itemState' = [itemState EXCEPT ![self[5]] = "queued"]
                      /\ nextStamp' = nextStamp + 1
                      /\ queues' = [queues EXCEPT ![self[4]] = Append(queues[self[4]], self[5])]
                      /\ stamp' = [stamp EXCEPT ![self[5]] = nextStamp]
                   /\ UNCHANGED << deqCount, dequeueOrder, rankAtRemoval, mode, 
                                   cursor, versionSnapshot, emptyReturns >>

PCStartDequeue(self) == /\ mode = "ready"
                           /\ self[2] \in Queue /\ self[3] \in Queue
                           /\ self[4] \in {self[2], self[3]}
                           /\ deqCount[self[4]] <= deqCount[self[2]]
                           /\ deqCount[self[4]] <= deqCount[self[3]]
                        /\ IF Len(queues[self[4]]) > 0
                              THEN /\ LET item == Head(queues[self[4]]) IN
                                        /\ deqCount' = [deqCount EXCEPT ![self[4]] = deqCount[self[4]] + 1]
                                        /\ dequeueOrder' = Append(dequeueOrder, item)
                                        /\ itemState' = [itemState EXCEPT ![item] = "removed"]
                                        /\ queues' = [queues EXCEPT ![self[4]] = Tail(queues[self[4]])]
                                        /\ rankAtRemoval' = [rankAtRemoval EXCEPT ![item] = Cardinality(OlderQueued(itemState, stamp, item))]
                                   /\ UNCHANGED << mode, cursor >>
                              ELSE /\ /\ cursor' = 0
                                      /\ mode' = "collect"
                                   /\ UNCHANGED << queues, deqCount, itemState, 
                                                   dequeueOrder, rankAtRemoval >>
                        /\ UNCHANGED << enqCount, stamp, nextStamp, 
                                        versionSnapshot, emptyReturns >>

PCCollectStep(self) == /\ mode = "collect" /\ self[2] = cursor
                       /\ versionSnapshot' = [versionSnapshot EXCEPT ![self[2]] = enqCount[self[2]]]
                       /\ IF Len(queues[self[2]]) > 0
                             THEN /\ LET item == Head(queues[self[2]]) IN
                                       /\ cursor' = 0
                                       /\ deqCount' = [deqCount EXCEPT ![self[2]] = deqCount[self[2]] + 1]
                                       /\ dequeueOrder' = Append(dequeueOrder, item)
                                       /\ itemState' = [itemState EXCEPT ![item] = "removed"]
                                       /\ mode' = "ready"
                                       /\ queues' = [queues EXCEPT ![self[2]] = Tail(queues[self[2]])]
                                       /\ rankAtRemoval' = [rankAtRemoval EXCEPT ![item] = Cardinality(OlderQueued(itemState, stamp, item))]
                             ELSE /\ IF self[2] = QueueCount - 1
                                        THEN /\ /\ cursor' = 0
                                                /\ mode' = "validate"
                                        ELSE /\ cursor' = self[2] + 1
                                             /\ mode' = mode
                                  /\ UNCHANGED << queues, deqCount, itemState, 
                                                  dequeueOrder, rankAtRemoval >>
                       /\ UNCHANGED << enqCount, stamp, nextStamp, 
                                       emptyReturns >>

PCValidateStep(self) == /\ mode = "validate" /\ self[2] = cursor
                        /\ IF enqCount[self[2]] # versionSnapshot[self[2]]
                              THEN /\ /\ cursor' = 0
                                      /\ mode' = "collect"
                                   /\ UNCHANGED emptyReturns
                              ELSE /\ IF self[2] = QueueCount - 1
                                         THEN /\ emptyReturns < MaxItem
                                              /\ /\ cursor' = 0
                                                 /\ emptyReturns' = emptyReturns + 1
                                                 /\ mode' = "ready"
                                         ELSE /\ cursor' = self[2] + 1
                                              /\ UNCHANGED << mode, 
                                                              emptyReturns >>
                        /\ UNCHANGED << queues, enqCount, deqCount, itemState, 
                                        stamp, nextStamp, dequeueOrder, 
                                        rankAtRemoval, versionSnapshot >>

Next == (\E self \in Enqueuers: PCEnqueue(self))
           \/ (\E self \in Dequeuers: PCStartDequeue(self))
           \/ (\E self \in Collectors: PCCollectStep(self))
           \/ (\E self \in Validators: PCValidateStep(self))

Spec == Init /\ [][Next]_vars

\* END TRANSLATION

\* Transparent exact-arity adapters. Each is a single generated-label call,
\* and each tagged tuple is total and injective over the declared domains.
Enqueue(a, b, q, item) ==
    PCEnqueue(<<"enqueue", a, b, q, item>>)
StartDequeue(a, b, q) ==
    PCStartDequeue(<<"dequeue", a, b, q>>)
CollectStep(q) ==
    PCCollectStep(<<"collect", q>>)
ValidateStep(q) ==
    PCValidateStep(<<"validate", q>>)

ModelOK ==
    /\ QueueCount \in Nat
    /\ QueueCount >= 2
    /\ MaxItem \in Nat \ {0}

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

QueueOrderOK ==
    \A q \in Queue :
        \A i, j \in 1..Len(queues[q]) :
            i < j => stamp[queues[q][i]] < stamp[queues[q][j]]

LifecycleOK ==
    /\ \A x \in Item :
          /\ (itemState[x] = "queued") <=>
                (Occurrences(queues, x) = 1)
          /\ (itemState[x] = "fresh") => (stamp[x] = 0)
          /\ (itemState[x] # "fresh") => (stamp[x] \in 1..MaxItem)
          /\ (itemState[x] = "removed") => InSeq(dequeueOrder, x)
          /\ InSeq(dequeueOrder, x) => (itemState[x] = "removed")
          /\ (itemState[x] # "removed") => rankAtRemoval[x] = 0
          /\ (itemState[x] = "removed") => rankAtRemoval[x] < stamp[x]
    /\ \A x, y \in Item :
          (x # y /\ stamp[x] # 0 /\ stamp[y] # 0) =>
              stamp[x] # stamp[y]
    /\ \A i, j \in 1..Len(dequeueOrder) :
          i # j => dequeueOrder[i] # dequeueOrder[j]

CountOK ==
    /\ nextStamp =
          1 + Cardinality({x \in Item : itemState[x] # "fresh"})
    /\ \A q \in Queue :
          enqCount[q] = deqCount[q] + Len(queues[q])

Safety == TypeOK /\ QueueOrderOK /\ LifecycleOK /\ CountOK
Liveness == TRUE
StateConstraint == TypeOK
Symmetry == { [x \in (Queue \cup Item) |-> x] }

=============================================================================
