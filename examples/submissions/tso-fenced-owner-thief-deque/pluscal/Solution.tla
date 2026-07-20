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

(* --algorithm TSODeque {
variables
  phase = [p \in Proc |-> "idle"],
  memTop = 0,
  memBottom = 0,
  memSlots = [i \in Index |-> None],
  storeBuffer = [p \in Proc |-> <<>>],
  contents = <<>>,
  pending = None,
  result = [p \in Proc |-> None],
  savedTop = [p \in Proc |-> 0],
  savedBottom = [p \in Proc |-> 0],
  savedItem = [p \in Proc |-> None],
  pushes = 0,
  pops = 0,
  steals = 0,
  begunSteals = 0,
  fences = [p \in Proc |-> 0];

define {
  PopReserved ==
    \/ phase[Owner] \in {"popTop", "popClaim"}
    \/ /\ phase[Owner] = "popFence"
       /\ storeBuffer[Owner] = <<>>

  LiveLength ==
    IF PopReserved
    THEN IF memTop <= memBottom THEN memBottom - memTop + 1 ELSE 0
    ELSE memBottom - memTop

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
    /\ \A p \in Proc :
         (storeBuffer[p] # <<>>) ~> (storeBuffer[p] = <<>>)

  StateConstraint ==
    /\ memTop <= Bound
    /\ memBottom <= Bound
    /\ \A p \in Proc : Len(storeBuffer[p]) <= 2
}

process (PushValue \in Item) {
BeginPush:
    await /\ phase[Owner] = "idle"
          /\ pushes < MaxOps
          /\ memBottom - memTop < Capacity - 1
          /\ storeBuffer[Owner] = <<>>;
    phase[Owner] := "pushSlot";
    pending := self;
    result[Owner] := None;
    goto BeginPush;
}

fair process (PushStep = <<"push-step", Owner>>) {
BufferPushSlot:
      await /\ phase[Owner] = "pushSlot"
            /\ pending \in Item;
      storeBuffer[Owner] :=
        Append(storeBuffer[Owner],
               SlotRecord(memBottom % Capacity, pending));
      phase[Owner] := "pushBottom";
BufferPushBottom:
      await /\ phase[Owner] = "pushBottom"
            /\ IF storeBuffer[Owner] = <<>>
                  THEN memSlots[memBottom % Capacity] = pending
                  ELSE /\ Len(storeBuffer[Owner]) = 1
                       /\ Head(storeBuffer[Owner]) =
                            SlotRecord(memBottom % Capacity, pending);
      storeBuffer[Owner] :=
        Append(storeBuffer[Owner],
               BottomRecord(memBottom + 1, None));
      phase[Owner] := "pushDrain";
FinishPush:
      await /\ phase[Owner] = "pushDrain"
            /\ storeBuffer[Owner] = <<>>;
      phase[Owner] := "idle";
      pending := None;
      pushes := pushes + 1;
      goto BufferPushSlot;
}

fair process (PopStep = <<"pop-step", Owner>>) {
BeginPop:
      await /\ phase[Owner] = "idle"
            /\ pops < MaxOps
            /\ storeBuffer[Owner] = <<>>;
      phase[Owner] := "popBottom";
      result[Owner] := None;
BufferPopBottom:
      await phase[Owner] = "popBottom";
      if (memBottom = memTop) {
        phase[Owner] := "popFinish";
        result[Owner] := Empty;
        savedTop[Owner] := memTop;
        savedBottom[Owner] := memBottom;
        savedItem[Owner] := None;
        goto FinishPop;
      } else {
        with (b = memBottom - 1) {
          storeBuffer[Owner] :=
            Append(storeBuffer[Owner], BottomRecord(b, None));
          savedBottom[Owner] := b;
          phase[Owner] := "popFence";
        };
      };
PassPopFence:
      await /\ phase[Owner] = "popFence"
            /\ storeBuffer[Owner] = <<>>;
      phase[Owner] := "popTop";
      fences[Owner] := fences[Owner] + 1;
ReadPopTop:
      await phase[Owner] = "popTop";
      savedTop[Owner] := memTop;
      savedItem[Owner] := memSlots[savedBottom[Owner] % Capacity];
      phase[Owner] := "popClaim";
ClaimPop:
      await phase[Owner] = "popClaim";
      with (t = savedTop[Owner],
            b = savedBottom[Owner],
            x = savedItem[Owner]) {
        if (t < b) {
          contents := SubSeq(contents, 1, Len(contents) - 1);
          result[Owner] := x;
        } else if (t = b) {
          if (memTop = t) {
            memTop := t + 1;
            memBottom := t + 1;
            contents := <<>>;
            result[Owner] := x;
          } else {
            memBottom := memTop;
            contents := <<>>;
            result[Owner] := Empty;
          };
        } else {
          memBottom := memTop;
          contents := <<>>;
          result[Owner] := Empty;
        };
      };
      phase[Owner] := "popFinish";
FinishPop:
      await phase[Owner] = "popFinish";
      phase[Owner] := "idle";
      pops := pops + 1;
      goto BeginPop;
}

fair process (ThiefStep \in Thief) {
BeginSteal:
    await /\ phase[self] = "idle"
          /\ begunSteals < MaxOps
          /\ storeBuffer[self] = <<>>;
    phase[self] := "stealTop";
    result[self] := None;
    begunSteals := begunSteals + 1;
ReadStealTop:
    await phase[self] = "stealTop";
    savedTop[self] := memTop;
    phase[self] := "stealBottom";
ReadStealBottom:
    await phase[self] = "stealBottom";
    savedBottom[self] := memBottom;
    if (savedTop[self] < memBottom) {
      phase[self] := "stealItem";
    } else {
      phase[self] := "stealFinish";
      result[self] := Empty;
      goto FinishSteal;
    };
ReadStealItem:
    await phase[self] = "stealItem";
    savedItem[self] := memSlots[savedTop[self] % Capacity];
    phase[self] := "stealClaim";
ClaimSteal:
    await phase[self] = "stealClaim";
    if (/\ memTop = savedTop[self]
        /\ savedTop[self] < savedBottom[self]) {
      memTop := memTop + 1;
      contents := SubSeq(contents, 2, Len(contents));
      result[self] := savedItem[self];
    } else {
      result[self] := Empty;
    };
    phase[self] := "stealFinish";
FinishSteal:
    await phase[self] = "stealFinish";
    phase[self] := "idle";
    steals := steals + 1;
    goto BeginSteal;
}

fair+ process (Flusher \in Proc) {
Flush:
    await storeBuffer[self] # <<>>;
    with (w = Head(storeBuffer[self])) {
      storeBuffer[self] := Tail(storeBuffer[self]);
      if (w.kind = "slot") {
        memSlots[w.index] := w.itemValue;
      } else {
        if (w.natValue = memBottom + 1) {
          contents := Append(contents,
                             memSlots[memBottom % Capacity]);
        };
        memBottom := w.natValue;
      };
    };
    goto Flush;
}
} *)
\* BEGIN TRANSLATION (chksum(pcal) = "1008cd4c" /\ chksum(tla) = "2f0e1079")
VARIABLES phase, memTop, memBottom, memSlots, storeBuffer, contents, pending, 
          result, savedTop, savedBottom, savedItem, pushes, pops, steals, 
          begunSteals, fences, pc

(* define statement *)
PopReserved ==
  \/ phase[Owner] \in {"popTop", "popClaim"}
  \/ /\ phase[Owner] = "popFence"
     /\ storeBuffer[Owner] = <<>>

LiveLength ==
  IF PopReserved
  THEN IF memTop <= memBottom THEN memBottom - memTop + 1 ELSE 0
  ELSE memBottom - memTop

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
  /\ \A p \in Proc :
       (storeBuffer[p] # <<>>) ~> (storeBuffer[p] = <<>>)

StateConstraint ==
  /\ memTop <= Bound
  /\ memBottom <= Bound
  /\ \A p \in Proc : Len(storeBuffer[p]) <= 2


vars == << phase, memTop, memBottom, memSlots, storeBuffer, contents, pending, 
           result, savedTop, savedBottom, savedItem, pushes, pops, steals, 
           begunSteals, fences, pc >>

ProcSet == (Item) \cup {<<"push-step", Owner>>} \cup {<<"pop-step", Owner>>} \cup (Thief) \cup (Proc)

Init == (* Global variables *)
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
        /\ pc = [self \in ProcSet |-> CASE self \in Item -> "BeginPush"
                                        [] self = <<"push-step", Owner>> -> "BufferPushSlot"
                                        [] self = <<"pop-step", Owner>> -> "BeginPop"
                                        [] self \in Thief -> "BeginSteal"
                                        [] self \in Proc -> "Flush"]

BeginPush(self) == /\ pc[self] = "BeginPush"
                   /\ /\ phase[Owner] = "idle"
                      /\ pushes < MaxOps
                      /\ memBottom - memTop < Capacity - 1
                      /\ storeBuffer[Owner] = <<>>
                   /\ phase' = [phase EXCEPT ![Owner] = "pushSlot"]
                   /\ pending' = self
                   /\ result' = [result EXCEPT ![Owner] = None]
                   /\ pc' = [pc EXCEPT ![self] = "BeginPush"]
                   /\ UNCHANGED << memTop, memBottom, memSlots, storeBuffer, 
                                   contents, savedTop, savedBottom, savedItem, 
                                   pushes, pops, steals, begunSteals, fences >>

PushValue(self) == BeginPush(self)

BufferPushSlot == /\ pc[<<"push-step", Owner>>] = "BufferPushSlot"
                  /\ /\ phase[Owner] = "pushSlot"
                     /\ pending \in Item
                  /\ storeBuffer' = [storeBuffer EXCEPT ![Owner] = Append(storeBuffer[Owner],
                                                                          SlotRecord(memBottom % Capacity, pending))]
                  /\ phase' = [phase EXCEPT ![Owner] = "pushBottom"]
                  /\ pc' = [pc EXCEPT ![<<"push-step", Owner>>] = "BufferPushBottom"]
                  /\ UNCHANGED << memTop, memBottom, memSlots, contents, 
                                  pending, result, savedTop, savedBottom, 
                                  savedItem, pushes, pops, steals, begunSteals, 
                                  fences >>

BufferPushBottom == /\ pc[<<"push-step", Owner>>] = "BufferPushBottom"
                    /\ /\ phase[Owner] = "pushBottom"
                       /\ IF storeBuffer[Owner] = <<>>
                             THEN memSlots[memBottom % Capacity] = pending
                             ELSE /\ Len(storeBuffer[Owner]) = 1
                                  /\ Head(storeBuffer[Owner]) =
                                       SlotRecord(memBottom % Capacity, pending)
                    /\ storeBuffer' = [storeBuffer EXCEPT ![Owner] = Append(storeBuffer[Owner],
                                                                            BottomRecord(memBottom + 1, None))]
                    /\ phase' = [phase EXCEPT ![Owner] = "pushDrain"]
                    /\ pc' = [pc EXCEPT ![<<"push-step", Owner>>] = "FinishPush"]
                    /\ UNCHANGED << memTop, memBottom, memSlots, contents, 
                                    pending, result, savedTop, savedBottom, 
                                    savedItem, pushes, pops, steals, 
                                    begunSteals, fences >>

FinishPush == /\ pc[<<"push-step", Owner>>] = "FinishPush"
              /\ /\ phase[Owner] = "pushDrain"
                 /\ storeBuffer[Owner] = <<>>
              /\ phase' = [phase EXCEPT ![Owner] = "idle"]
              /\ pending' = None
              /\ pushes' = pushes + 1
              /\ pc' = [pc EXCEPT ![<<"push-step", Owner>>] = "BufferPushSlot"]
              /\ UNCHANGED << memTop, memBottom, memSlots, storeBuffer, 
                              contents, result, savedTop, savedBottom, 
                              savedItem, pops, steals, begunSteals, fences >>

PushStep == BufferPushSlot \/ BufferPushBottom \/ FinishPush

BeginPop == /\ pc[<<"pop-step", Owner>>] = "BeginPop"
            /\ /\ phase[Owner] = "idle"
               /\ pops < MaxOps
               /\ storeBuffer[Owner] = <<>>
            /\ phase' = [phase EXCEPT ![Owner] = "popBottom"]
            /\ result' = [result EXCEPT ![Owner] = None]
            /\ pc' = [pc EXCEPT ![<<"pop-step", Owner>>] = "BufferPopBottom"]
            /\ UNCHANGED << memTop, memBottom, memSlots, storeBuffer, contents, 
                            pending, savedTop, savedBottom, savedItem, pushes, 
                            pops, steals, begunSteals, fences >>

BufferPopBottom == /\ pc[<<"pop-step", Owner>>] = "BufferPopBottom"
                   /\ phase[Owner] = "popBottom"
                   /\ IF memBottom = memTop
                         THEN /\ phase' = [phase EXCEPT ![Owner] = "popFinish"]
                              /\ result' = [result EXCEPT ![Owner] = Empty]
                              /\ savedTop' = [savedTop EXCEPT ![Owner] = memTop]
                              /\ savedBottom' = [savedBottom EXCEPT ![Owner] = memBottom]
                              /\ savedItem' = [savedItem EXCEPT ![Owner] = None]
                              /\ pc' = [pc EXCEPT ![<<"pop-step", Owner>>] = "FinishPop"]
                              /\ UNCHANGED storeBuffer
                         ELSE /\ LET b == memBottom - 1 IN
                                   /\ storeBuffer' = [storeBuffer EXCEPT ![Owner] = Append(storeBuffer[Owner], BottomRecord(b, None))]
                                   /\ savedBottom' = [savedBottom EXCEPT ![Owner] = b]
                                   /\ phase' = [phase EXCEPT ![Owner] = "popFence"]
                              /\ pc' = [pc EXCEPT ![<<"pop-step", Owner>>] = "PassPopFence"]
                              /\ UNCHANGED << result, savedTop, savedItem >>
                   /\ UNCHANGED << memTop, memBottom, memSlots, contents, 
                                   pending, pushes, pops, steals, begunSteals, 
                                   fences >>

PassPopFence == /\ pc[<<"pop-step", Owner>>] = "PassPopFence"
                /\ /\ phase[Owner] = "popFence"
                   /\ storeBuffer[Owner] = <<>>
                /\ phase' = [phase EXCEPT ![Owner] = "popTop"]
                /\ fences' = [fences EXCEPT ![Owner] = fences[Owner] + 1]
                /\ pc' = [pc EXCEPT ![<<"pop-step", Owner>>] = "ReadPopTop"]
                /\ UNCHANGED << memTop, memBottom, memSlots, storeBuffer, 
                                contents, pending, result, savedTop, 
                                savedBottom, savedItem, pushes, pops, steals, 
                                begunSteals >>

ReadPopTop == /\ pc[<<"pop-step", Owner>>] = "ReadPopTop"
              /\ phase[Owner] = "popTop"
              /\ savedTop' = [savedTop EXCEPT ![Owner] = memTop]
              /\ savedItem' = [savedItem EXCEPT ![Owner] = memSlots[savedBottom[Owner] % Capacity]]
              /\ phase' = [phase EXCEPT ![Owner] = "popClaim"]
              /\ pc' = [pc EXCEPT ![<<"pop-step", Owner>>] = "ClaimPop"]
              /\ UNCHANGED << memTop, memBottom, memSlots, storeBuffer, 
                              contents, pending, result, savedBottom, pushes, 
                              pops, steals, begunSteals, fences >>

ClaimPop == /\ pc[<<"pop-step", Owner>>] = "ClaimPop"
            /\ phase[Owner] = "popClaim"
            /\ LET t == savedTop[Owner] IN
                 LET b == savedBottom[Owner] IN
                   LET x == savedItem[Owner] IN
                     IF t < b
                        THEN /\ contents' = SubSeq(contents, 1, Len(contents) - 1)
                             /\ result' = [result EXCEPT ![Owner] = x]
                             /\ UNCHANGED << memTop, memBottom >>
                        ELSE /\ IF t = b
                                   THEN /\ IF memTop = t
                                              THEN /\ memTop' = t + 1
                                                   /\ memBottom' = t + 1
                                                   /\ contents' = <<>>
                                                   /\ result' = [result EXCEPT ![Owner] = x]
                                              ELSE /\ memBottom' = memTop
                                                   /\ contents' = <<>>
                                                   /\ result' = [result EXCEPT ![Owner] = Empty]
                                                   /\ UNCHANGED memTop
                                   ELSE /\ memBottom' = memTop
                                        /\ contents' = <<>>
                                        /\ result' = [result EXCEPT ![Owner] = Empty]
                                        /\ UNCHANGED memTop
            /\ phase' = [phase EXCEPT ![Owner] = "popFinish"]
            /\ pc' = [pc EXCEPT ![<<"pop-step", Owner>>] = "FinishPop"]
            /\ UNCHANGED << memSlots, storeBuffer, pending, savedTop, 
                            savedBottom, savedItem, pushes, pops, steals, 
                            begunSteals, fences >>

FinishPop == /\ pc[<<"pop-step", Owner>>] = "FinishPop"
             /\ phase[Owner] = "popFinish"
             /\ phase' = [phase EXCEPT ![Owner] = "idle"]
             /\ pops' = pops + 1
             /\ pc' = [pc EXCEPT ![<<"pop-step", Owner>>] = "BeginPop"]
             /\ UNCHANGED << memTop, memBottom, memSlots, storeBuffer, 
                             contents, pending, result, savedTop, savedBottom, 
                             savedItem, pushes, steals, begunSteals, fences >>

PopStep == BeginPop \/ BufferPopBottom \/ PassPopFence \/ ReadPopTop
              \/ ClaimPop \/ FinishPop

BeginSteal(self) == /\ pc[self] = "BeginSteal"
                    /\ /\ phase[self] = "idle"
                       /\ begunSteals < MaxOps
                       /\ storeBuffer[self] = <<>>
                    /\ phase' = [phase EXCEPT ![self] = "stealTop"]
                    /\ result' = [result EXCEPT ![self] = None]
                    /\ begunSteals' = begunSteals + 1
                    /\ pc' = [pc EXCEPT ![self] = "ReadStealTop"]
                    /\ UNCHANGED << memTop, memBottom, memSlots, storeBuffer, 
                                    contents, pending, savedTop, savedBottom, 
                                    savedItem, pushes, pops, steals, fences >>

ReadStealTop(self) == /\ pc[self] = "ReadStealTop"
                      /\ phase[self] = "stealTop"
                      /\ savedTop' = [savedTop EXCEPT ![self] = memTop]
                      /\ phase' = [phase EXCEPT ![self] = "stealBottom"]
                      /\ pc' = [pc EXCEPT ![self] = "ReadStealBottom"]
                      /\ UNCHANGED << memTop, memBottom, memSlots, storeBuffer, 
                                      contents, pending, result, savedBottom, 
                                      savedItem, pushes, pops, steals, 
                                      begunSteals, fences >>

ReadStealBottom(self) == /\ pc[self] = "ReadStealBottom"
                         /\ phase[self] = "stealBottom"
                         /\ savedBottom' = [savedBottom EXCEPT ![self] = memBottom]
                         /\ IF savedTop[self] < memBottom
                               THEN /\ phase' = [phase EXCEPT ![self] = "stealItem"]
                                    /\ pc' = [pc EXCEPT ![self] = "ReadStealItem"]
                                    /\ UNCHANGED result
                               ELSE /\ phase' = [phase EXCEPT ![self] = "stealFinish"]
                                    /\ result' = [result EXCEPT ![self] = Empty]
                                    /\ pc' = [pc EXCEPT ![self] = "FinishSteal"]
                         /\ UNCHANGED << memTop, memBottom, memSlots, 
                                         storeBuffer, contents, pending, 
                                         savedTop, savedItem, pushes, pops, 
                                         steals, begunSteals, fences >>

ReadStealItem(self) == /\ pc[self] = "ReadStealItem"
                       /\ phase[self] = "stealItem"
                       /\ savedItem' = [savedItem EXCEPT ![self] = memSlots[savedTop[self] % Capacity]]
                       /\ phase' = [phase EXCEPT ![self] = "stealClaim"]
                       /\ pc' = [pc EXCEPT ![self] = "ClaimSteal"]
                       /\ UNCHANGED << memTop, memBottom, memSlots, 
                                       storeBuffer, contents, pending, result, 
                                       savedTop, savedBottom, pushes, pops, 
                                       steals, begunSteals, fences >>

ClaimSteal(self) == /\ pc[self] = "ClaimSteal"
                    /\ phase[self] = "stealClaim"
                    /\ IF /\ memTop = savedTop[self]
                          /\ savedTop[self] < savedBottom[self]
                          THEN /\ memTop' = memTop + 1
                               /\ contents' = SubSeq(contents, 2, Len(contents))
                               /\ result' = [result EXCEPT ![self] = savedItem[self]]
                          ELSE /\ result' = [result EXCEPT ![self] = Empty]
                               /\ UNCHANGED << memTop, contents >>
                    /\ phase' = [phase EXCEPT ![self] = "stealFinish"]
                    /\ pc' = [pc EXCEPT ![self] = "FinishSteal"]
                    /\ UNCHANGED << memBottom, memSlots, storeBuffer, pending, 
                                    savedTop, savedBottom, savedItem, pushes, 
                                    pops, steals, begunSteals, fences >>

FinishSteal(self) == /\ pc[self] = "FinishSteal"
                     /\ phase[self] = "stealFinish"
                     /\ phase' = [phase EXCEPT ![self] = "idle"]
                     /\ steals' = steals + 1
                     /\ pc' = [pc EXCEPT ![self] = "BeginSteal"]
                     /\ UNCHANGED << memTop, memBottom, memSlots, storeBuffer, 
                                     contents, pending, result, savedTop, 
                                     savedBottom, savedItem, pushes, pops, 
                                     begunSteals, fences >>

ThiefStep(self) == BeginSteal(self) \/ ReadStealTop(self)
                      \/ ReadStealBottom(self) \/ ReadStealItem(self)
                      \/ ClaimSteal(self) \/ FinishSteal(self)

Flush(self) == /\ pc[self] = "Flush"
               /\ storeBuffer[self] # <<>>
               /\ LET w == Head(storeBuffer[self]) IN
                    /\ storeBuffer' = [storeBuffer EXCEPT ![self] = Tail(storeBuffer[self])]
                    /\ IF w.kind = "slot"
                          THEN /\ memSlots' = [memSlots EXCEPT ![w.index] = w.itemValue]
                               /\ UNCHANGED << memBottom, contents >>
                          ELSE /\ IF w.natValue = memBottom + 1
                                     THEN /\ contents' = Append(contents,
                                                                memSlots[memBottom % Capacity])
                                     ELSE /\ TRUE
                                          /\ UNCHANGED contents
                               /\ memBottom' = w.natValue
                               /\ UNCHANGED memSlots
               /\ pc' = [pc EXCEPT ![self] = "Flush"]
               /\ UNCHANGED << phase, memTop, pending, result, savedTop, 
                               savedBottom, savedItem, pushes, pops, steals, 
                               begunSteals, fences >>

Flusher(self) == Flush(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == PushStep \/ PopStep
           \/ (\E self \in Item: PushValue(self))
           \/ (\E self \in Thief: ThiefStep(self))
           \/ (\E self \in Proc: Flusher(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ WF_vars(PushStep)
        /\ WF_vars(PopStep)
        /\ \A self \in Thief : WF_vars(ThiefStep(self))
        /\ \A self \in Proc : SF_vars(Flusher(self))

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION 

=============================================================================
