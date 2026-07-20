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

BeginPushers == {"begin-push"} \X Item
ThiefBeginners == {"begin-steal"} \X (Proc \ {Owner})
ThiefTopReaders == {"read-steal-top"} \X (Proc \ {Owner})
ThiefBottomReaders == {"read-steal-bottom"} \X (Proc \ {Owner})
ThiefItemReaders == {"read-steal-item"} \X (Proc \ {Owner})
ThiefClaimers == {"claim-steal"} \X (Proc \ {Owner})
ThiefFinishers == {"finish-steal"} \X (Proc \ {Owner})

(* --algorithm ChaseLevDeque {
variables
  phase = [p \in Proc |-> "idle"],
  top = 0,
  bottom = 0,
  capacity = InitialCapacity,
  slots = [i \in Indices |-> None],
  contents = <<>>,
  pending = None,
  result = [p \in Proc |-> None],
  savedTop = [p \in Proc |-> 0],
  savedBottom = [p \in Proc |-> 0],
  savedItem = [p \in Proc |-> None],
  pushes = 0,
  pops = 0,
  steals = 0,
  grown = FALSE,
  growthTop = 0,
  begunSteals = 0;

process (BeginPusher \in BeginPushers) {
BeginPushLoop:
  while (TRUE) {
    await phase[Owner] = "idle"
          /\ pushes < MaxOps
          /\ bottom - top < capacity - 1;
    phase[Owner] := "pushReady" ||
    pending := self[2] ||
    result[Owner] := None;
  };
}

process (Grower \in {"grow"}) {
GrowLoop:
  while (TRUE) {
    await phase[Owner] = "idle"
          /\ pushes < MaxOps
          /\ capacity = InitialCapacity
          /\ bottom - top = capacity - 1;
    slots := [i \in Indices |->
                IF \E j \in top..(bottom - 1) : i = j % MaxCapacity
                THEN LET j == CHOOSE k \in top..(bottom - 1) :
                                      i = k % MaxCapacity
                     IN slots[j % capacity]
                ELSE slots[i]] ||
    capacity := MaxCapacity ||
    grown := TRUE ||
    growthTop := top;
  };
}

fair process (BottomWriter \in {"write-bottom"}) {
WriteBottomLoop:
  while (TRUE) {
    await phase[Owner] = "pushReady";
    slots[bottom % capacity] := pending ||
    phase[Owner] := "pushPublish";
  };
}

fair process (BottomPublisher \in {"publish-bottom"}) {
PublishBottomLoop:
  while (TRUE) {
    await phase[Owner] = "pushPublish" /\ pending \in Item;
    bottom := bottom + 1 ||
    contents := Append(contents, pending) ||
    pushes := pushes + 1 ||
    phase[Owner] := "idle" ||
    pending := None;
  };
}

process (PopBeginner \in {"begin-pop"}) {
BeginPopLoop:
  while (TRUE) {
    await phase[Owner] = "idle" /\ pops < MaxOps;
    phase[Owner] := "popRead" ||
    result[Owner] := None;
  };
}

fair process (PopReader \in {"read-pop"}) {
ReadPopLoop:
  while (TRUE) {
    await phase[Owner] = "popRead";
    if (bottom = top) {
      result[Owner] := Empty ||
      savedBottom[Owner] := bottom ||
      savedTop[Owner] := top ||
      savedItem[Owner] := None ||
      phase[Owner] := "popFinish";
    } else {
      bottom := bottom - 1 ||
      savedBottom[Owner] := bottom - 1 ||
      savedTop[Owner] := top ||
      savedItem[Owner] := slots[(bottom - 1) % capacity] ||
      phase[Owner] := "popClaim" ||
      result[Owner] := None;
    };
  };
}

fair process (PopClaimer \in {"claim-pop"}) {
ClaimPopLoop:
  while (TRUE) {
    await phase[Owner] = "popClaim";
    if (savedTop[Owner] < savedBottom[Owner]) {
      result[Owner] := savedItem[Owner] ||
      contents := SubSeq(contents, 1, Len(contents) - 1) ||
      phase[Owner] := "popFinish";
    } else {
      if (top = savedBottom[Owner] /\ top = savedTop[Owner]) {
        top := top + 1 ||
        bottom := top + 1 ||
        result[Owner] := savedItem[Owner] ||
        contents := <<>> ||
        phase[Owner] := "popFinish";
      } else {
        bottom := top ||
        result[Owner] := Empty ||
        contents := <<>> ||
        phase[Owner] := "popFinish";
      };
    };
  };
}

fair process (PopFinisher \in {"finish-pop"}) {
FinishPopLoop:
  while (TRUE) {
    await phase[Owner] = "popFinish"
          /\ pending = None
          /\ result[Owner] \in Item \cup {Empty};
    phase[Owner] := "idle" ||
    pops := pops + 1;
  };
}

process (StealBeginner \in ThiefBeginners) {
BeginStealLoop:
  while (TRUE) {
    await phase[self[2]] = "idle" /\ begunSteals < MaxOps;
    phase[self[2]] := "stealTop" ||
    result[self[2]] := None ||
    begunSteals := begunSteals + 1;
  };
}

fair process (StealTopReader \in ThiefTopReaders) {
ReadStealTopLoop:
  while (TRUE) {
    await phase[self[2]] = "stealTop";
    savedTop[self[2]] := top ||
    phase[self[2]] := "stealBottom";
  };
}

fair process (StealBottomReader \in ThiefBottomReaders) {
ReadStealBottomLoop:
  while (TRUE) {
    await phase[self[2]] = "stealBottom";
    savedBottom[self[2]] := bottom;
    if (savedTop[self[2]] < bottom) {
      phase[self[2]] := "stealItem";
    } else {
      phase[self[2]] := "stealFinish" ||
      result[self[2]] := Empty;
    };
  };
}

fair process (StealItemReader \in ThiefItemReaders) {
ReadStealItemLoop:
  while (TRUE) {
    await phase[self[2]] = "stealItem";
    savedItem[self[2]] := slots[savedTop[self[2]] % capacity] ||
    phase[self[2]] := "stealClaim";
  };
}

fair process (StealClaimer \in ThiefClaimers) {
ClaimStealLoop:
  while (TRUE) {
    await phase[self[2]] = "stealClaim";
    if (savedTop[self[2]] = top
        /\ savedTop[self[2]] < savedBottom[self[2]]) {
      top := top + 1 ||
      contents := SubSeq(contents, 2, Len(contents)) ||
      result[self[2]] := savedItem[self[2]];
    } else {
      result[self[2]] := Empty;
    };
    phase[self[2]] := "stealFinish";
  };
}

fair process (StealFinisher \in ThiefFinishers) {
FinishStealLoop:
  while (TRUE) {
    await phase[self[2]] = "stealFinish";
    phase[self[2]] := "idle" ||
    steals := steals + 1;
  };
}
} *)
\* BEGIN TRANSLATION
VARIABLES phase, top, bottom, capacity, slots, contents, pending, result, 
          savedTop, savedBottom, savedItem, pushes, pops, steals, grown, 
          growthTop, begunSteals

vars == << phase, top, bottom, capacity, slots, contents, pending, result, 
           savedTop, savedBottom, savedItem, pushes, pops, steals, grown, 
           growthTop, begunSteals >>

ProcSet == (BeginPushers) \cup ({"grow"}) \cup ({"write-bottom"}) \cup ({"publish-bottom"}) \cup ({"begin-pop"}) \cup ({"read-pop"}) \cup ({"claim-pop"}) \cup ({"finish-pop"}) \cup (ThiefBeginners) \cup (ThiefTopReaders) \cup (ThiefBottomReaders) \cup (ThiefItemReaders) \cup (ThiefClaimers) \cup (ThiefFinishers)

Init == (* Global variables *)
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

BeginPusher(self) == /\ phase[Owner] = "idle"
                        /\ pushes < MaxOps
                        /\ bottom - top < capacity - 1
                     /\ /\ pending' = self[2]
                        /\ phase' = [phase EXCEPT ![Owner] = "pushReady"]
                        /\ result' = [result EXCEPT ![Owner] = None]
                     /\ UNCHANGED << top, bottom, capacity, slots, contents, 
                                     savedTop, savedBottom, savedItem, pushes, 
                                     pops, steals, grown, growthTop, 
                                     begunSteals >>

Grower(self) == /\ phase[Owner] = "idle"
                   /\ pushes < MaxOps
                   /\ capacity = InitialCapacity
                   /\ bottom - top = capacity - 1
                /\ /\ capacity' = MaxCapacity
                   /\ grown' = TRUE
                   /\ growthTop' = top
                   /\ slots' = [i \in Indices |->
                                  IF \E j \in top..(bottom - 1) : i = j % MaxCapacity
                                  THEN LET j == CHOOSE k \in top..(bottom - 1) :
                                                        i = k % MaxCapacity
                                       IN slots[j % capacity]
                                  ELSE slots[i]]
                /\ UNCHANGED << phase, top, bottom, contents, pending, result, 
                                savedTop, savedBottom, savedItem, pushes, pops, 
                                steals, begunSteals >>

BottomWriter(self) == /\ phase[Owner] = "pushReady"
                      /\ /\ phase' = [phase EXCEPT ![Owner] = "pushPublish"]
                         /\ slots' = [slots EXCEPT ![bottom % capacity] = pending]
                      /\ UNCHANGED << top, bottom, capacity, contents, pending, 
                                      result, savedTop, savedBottom, savedItem, 
                                      pushes, pops, steals, grown, growthTop, 
                                      begunSteals >>

BottomPublisher(self) == /\ phase[Owner] = "pushPublish" /\ pending \in Item
                         /\ /\ bottom' = bottom + 1
                            /\ contents' = Append(contents, pending)
                            /\ pending' = None
                            /\ phase' = [phase EXCEPT ![Owner] = "idle"]
                            /\ pushes' = pushes + 1
                         /\ UNCHANGED << top, capacity, slots, result, 
                                         savedTop, savedBottom, savedItem, 
                                         pops, steals, grown, growthTop, 
                                         begunSteals >>

PopBeginner(self) == /\ phase[Owner] = "idle" /\ pops < MaxOps
                     /\ /\ phase' = [phase EXCEPT ![Owner] = "popRead"]
                        /\ result' = [result EXCEPT ![Owner] = None]
                     /\ UNCHANGED << top, bottom, capacity, slots, contents, 
                                     pending, savedTop, savedBottom, savedItem, 
                                     pushes, pops, steals, grown, growthTop, 
                                     begunSteals >>

PopReader(self) == /\ phase[Owner] = "popRead"
                   /\ IF bottom = top
                         THEN /\ /\ phase' = [phase EXCEPT ![Owner] = "popFinish"]
                                 /\ result' = [result EXCEPT ![Owner] = Empty]
                                 /\ savedBottom' = [savedBottom EXCEPT ![Owner] = bottom]
                                 /\ savedItem' = [savedItem EXCEPT ![Owner] = None]
                                 /\ savedTop' = [savedTop EXCEPT ![Owner] = top]
                              /\ UNCHANGED bottom
                         ELSE /\ /\ bottom' = bottom - 1
                                 /\ phase' = [phase EXCEPT ![Owner] = "popClaim"]
                                 /\ result' = [result EXCEPT ![Owner] = None]
                                 /\ savedBottom' = [savedBottom EXCEPT ![Owner] = bottom - 1]
                                 /\ savedItem' = [savedItem EXCEPT ![Owner] = slots[(bottom - 1) % capacity]]
                                 /\ savedTop' = [savedTop EXCEPT ![Owner] = top]
                   /\ UNCHANGED << top, capacity, slots, contents, pending, 
                                   pushes, pops, steals, grown, growthTop, 
                                   begunSteals >>

PopClaimer(self) == /\ phase[Owner] = "popClaim"
                    /\ IF savedTop[Owner] < savedBottom[Owner]
                          THEN /\ /\ contents' = SubSeq(contents, 1, Len(contents) - 1)
                                  /\ phase' = [phase EXCEPT ![Owner] = "popFinish"]
                                  /\ result' = [result EXCEPT ![Owner] = savedItem[Owner]]
                               /\ UNCHANGED << top, bottom >>
                          ELSE /\ IF top = savedBottom[Owner] /\ top = savedTop[Owner]
                                     THEN /\ /\ bottom' = top + 1
                                             /\ contents' = <<>>
                                             /\ phase' = [phase EXCEPT ![Owner] = "popFinish"]
                                             /\ result' = [result EXCEPT ![Owner] = savedItem[Owner]]
                                             /\ top' = top + 1
                                     ELSE /\ /\ bottom' = top
                                             /\ contents' = <<>>
                                             /\ phase' = [phase EXCEPT ![Owner] = "popFinish"]
                                             /\ result' = [result EXCEPT ![Owner] = Empty]
                                          /\ top' = top
                    /\ UNCHANGED << capacity, slots, pending, savedTop, 
                                    savedBottom, savedItem, pushes, pops, 
                                    steals, grown, growthTop, begunSteals >>

PopFinisher(self) == /\ phase[Owner] = "popFinish"
                        /\ pending = None
                        /\ result[Owner] \in Item \cup {Empty}
                     /\ /\ phase' = [phase EXCEPT ![Owner] = "idle"]
                        /\ pops' = pops + 1
                     /\ UNCHANGED << top, bottom, capacity, slots, contents, 
                                     pending, result, savedTop, savedBottom, 
                                     savedItem, pushes, steals, grown, 
                                     growthTop, begunSteals >>

StealBeginner(self) == /\ phase[self[2]] = "idle" /\ begunSteals < MaxOps
                       /\ /\ begunSteals' = begunSteals + 1
                          /\ phase' = [phase EXCEPT ![self[2]] = "stealTop"]
                          /\ result' = [result EXCEPT ![self[2]] = None]
                       /\ UNCHANGED << top, bottom, capacity, slots, contents, 
                                       pending, savedTop, savedBottom, 
                                       savedItem, pushes, pops, steals, grown, 
                                       growthTop >>

StealTopReader(self) == /\ phase[self[2]] = "stealTop"
                        /\ /\ phase' = [phase EXCEPT ![self[2]] = "stealBottom"]
                           /\ savedTop' = [savedTop EXCEPT ![self[2]] = top]
                        /\ UNCHANGED << top, bottom, capacity, slots, contents, 
                                        pending, result, savedBottom, 
                                        savedItem, pushes, pops, steals, grown, 
                                        growthTop, begunSteals >>

StealBottomReader(self) == /\ phase[self[2]] = "stealBottom"
                           /\ savedBottom' = [savedBottom EXCEPT ![self[2]] = bottom]
                           /\ IF savedTop[self[2]] < bottom
                                 THEN /\ phase' = [phase EXCEPT ![self[2]] = "stealItem"]
                                      /\ UNCHANGED result
                                 ELSE /\ /\ phase' = [phase EXCEPT ![self[2]] = "stealFinish"]
                                         /\ result' = [result EXCEPT ![self[2]] = Empty]
                           /\ UNCHANGED << top, bottom, capacity, slots, 
                                           contents, pending, savedTop, 
                                           savedItem, pushes, pops, steals, 
                                           grown, growthTop, begunSteals >>

StealItemReader(self) == /\ phase[self[2]] = "stealItem"
                         /\ /\ phase' = [phase EXCEPT ![self[2]] = "stealClaim"]
                            /\ savedItem' = [savedItem EXCEPT ![self[2]] = slots[savedTop[self[2]] % capacity]]
                         /\ UNCHANGED << top, bottom, capacity, slots, 
                                         contents, pending, result, savedTop, 
                                         savedBottom, pushes, pops, steals, 
                                         grown, growthTop, begunSteals >>

StealClaimer(self) == /\ phase[self[2]] = "stealClaim"
                      /\ IF savedTop[self[2]] = top
                            /\ savedTop[self[2]] < savedBottom[self[2]]
                            THEN /\ /\ contents' = SubSeq(contents, 2, Len(contents))
                                    /\ result' = [result EXCEPT ![self[2]] = savedItem[self[2]]]
                                    /\ top' = top + 1
                            ELSE /\ result' = [result EXCEPT ![self[2]] = Empty]
                                 /\ UNCHANGED << top, contents >>
                      /\ phase' = [phase EXCEPT ![self[2]] = "stealFinish"]
                      /\ UNCHANGED << bottom, capacity, slots, pending, 
                                      savedTop, savedBottom, savedItem, pushes, 
                                      pops, steals, grown, growthTop, 
                                      begunSteals >>

StealFinisher(self) == /\ phase[self[2]] = "stealFinish"
                       /\ /\ phase' = [phase EXCEPT ![self[2]] = "idle"]
                          /\ steals' = steals + 1
                       /\ UNCHANGED << top, bottom, capacity, slots, contents, 
                                       pending, result, savedTop, savedBottom, 
                                       savedItem, pushes, pops, grown, 
                                       growthTop, begunSteals >>

Next == (\E self \in BeginPushers: BeginPusher(self))
           \/ (\E self \in {"grow"}: Grower(self))
           \/ (\E self \in {"write-bottom"}: BottomWriter(self))
           \/ (\E self \in {"publish-bottom"}: BottomPublisher(self))
           \/ (\E self \in {"begin-pop"}: PopBeginner(self))
           \/ (\E self \in {"read-pop"}: PopReader(self))
           \/ (\E self \in {"claim-pop"}: PopClaimer(self))
           \/ (\E self \in {"finish-pop"}: PopFinisher(self))
           \/ (\E self \in ThiefBeginners: StealBeginner(self))
           \/ (\E self \in ThiefTopReaders: StealTopReader(self))
           \/ (\E self \in ThiefBottomReaders: StealBottomReader(self))
           \/ (\E self \in ThiefItemReaders: StealItemReader(self))
           \/ (\E self \in ThiefClaimers: StealClaimer(self))
           \/ (\E self \in ThiefFinishers: StealFinisher(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {"write-bottom"} : WF_vars(BottomWriter(self))
        /\ \A self \in {"publish-bottom"} : WF_vars(BottomPublisher(self))
        /\ \A self \in {"read-pop"} : WF_vars(PopReader(self))
        /\ \A self \in {"claim-pop"} : WF_vars(PopClaimer(self))
        /\ \A self \in {"finish-pop"} : WF_vars(PopFinisher(self))
        /\ \A self \in ThiefTopReaders : WF_vars(StealTopReader(self))
        /\ \A self \in ThiefBottomReaders : WF_vars(StealBottomReader(self))
        /\ \A self \in ThiefItemReaders : WF_vars(StealItemReader(self))
        /\ \A self \in ThiefClaimers : WF_vars(StealClaimer(self))
        /\ \A self \in ThiefFinishers : WF_vars(StealFinisher(self))

\* END TRANSLATION

BeginPush(v) == v \in Item /\ BeginPusher(<<"begin-push", v>>)
Grow == Grower("grow")
WriteBottom == BottomWriter("write-bottom")
PublishBottom == BottomPublisher("publish-bottom")
BeginPop == PopBeginner("begin-pop")
ReadPop == PopReader("read-pop")
ClaimPop == PopClaimer("claim-pop")
FinishPop == PopFinisher("finish-pop")
BeginSteal(p) == p \in Proc \ {Owner} /\ StealBeginner(<<"begin-steal", p>>)
ReadStealTop(p) ==
  p \in Proc \ {Owner} /\ StealTopReader(<<"read-steal-top", p>>)
ReadStealBottom(p) ==
  p \in Proc \ {Owner} /\ StealBottomReader(<<"read-steal-bottom", p>>)
ReadStealItem(p) ==
  p \in Proc \ {Owner} /\ StealItemReader(<<"read-steal-item", p>>)
ClaimSteal(p) ==
  p \in Proc \ {Owner} /\ StealClaimer(<<"claim-steal", p>>)
FinishSteal(p) ==
  p \in Proc \ {Owner} /\ StealFinisher(<<"finish-steal", p>>)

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
