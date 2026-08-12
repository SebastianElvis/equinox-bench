------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Key, Data, LBA, MetaSlots, MaxTxn, NONE

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

LeafSlots == LBA \ MetaSlots

EmptyEntries == [k \in Key |-> NONE]
EntryMaps == [Key -> (Data \cup {NONE})]

MetaPages ==
  [kind : {"meta"}, txn : 1..MaxTxn, root : LeafSlots, ok : BOOLEAN]

LeafPages ==
  [kind : {"leaf"}, txn : 1..MaxTxn, entries : EntryMaps, ok : BOOLEAN]

ValidMetaPages == {p \in MetaPages : p.ok = TRUE}
ValidLeafPages == {p \in LeafPages : p.ok = TRUE}

WriteRecords == [lba : LBA, page : (MetaPages \cup LeafPages)]
CrashOutcomes == {"clean", "torn", "drop"}

LeafPage(t, e, b) ==
  [kind |-> "leaf", txn |-> t, entries |-> e, ok |-> b]

MetaPage(t, r, b) ==
  [kind |-> "meta", txn |-> t, root |-> r, ok |-> b]

TornPage(p) == [p EXCEPT !.ok = FALSE]

PendingLBAs == {w.lba : w \in V3}

UnusedLeafSlots ==
  {l \in LeafSlots : /\ V2[l] = NONE /\ l \notin PendingLBAs}

MetaScore(m) ==
  IF V2[m] \in ValidMetaPages THEN V2[m].txn ELSE 0

LowestMetaSlots ==
  {m \in MetaSlots :
    \A n \in MetaSlots : MetaScore(m) <= MetaScore(n)}

ValidMetaSlots == {m \in MetaSlots : V2[m] \in ValidMetaPages}
ValidLeafSlots == {l \in LeafSlots : V2[l] \in ValidLeafPages}

HighestMetaSlots ==
  {m \in ValidMetaSlots :
    \A n \in ValidMetaSlots : V2[n].txn <= V2[m].txn}

HighestLeafSlots ==
  {l \in ValidLeafSlots :
    \A n \in ValidLeafSlots : V2[n].txn <= V2[l].txn}

LoadedEntries ==
  IF V5 \in LeafSlots THEN
    IF V2[V5] \in ValidLeafPages THEN V2[V5].entries ELSE EmptyEntries
  ELSE EmptyEntries

ReachedWrites(l, outcomes) ==
  {w \in V3 : /\ w.lba = l /\ outcomes[w] # "drop"}

CrashValues(l, outcomes) ==
  LET reached == ReachedWrites(l, outcomes) IN
    IF reached = {} THEN {V2[l]}
    ELSE {IF outcomes[w] = "clean" THEN w.page ELSE TornPage(w.page) :
            w \in reached}

Init ==
  /\ V1 = [k \in Key |-> {}]
  /\ V2 = [l \in LBA |-> NONE]
  /\ V3 = {}
  /\ V4 = 1
  /\ V5 = NONE

A1(k, d) ==
  /\ k \in Key
  /\ d \in Data
  /\ V4 \in 1..MaxTxn
  /\ \E l \in UnusedLeafSlots :
       \E m \in LowestMetaSlots :
         /\ V1' = [V1 EXCEPT ![k] = @ \cup {d}]
         /\ V2' = V2
         /\ V3' = V3 \cup
              {[lba |-> l,
                page |-> LeafPage(V4, [LoadedEntries EXCEPT ![k] = d], TRUE)],
               [lba |-> m, page |-> MetaPage(V4, l, TRUE)]}
         /\ V4' = V4 + 1
         /\ V5' = V5

A2 ==
  \E w \in V3 :
    /\ V1' = V1
    /\ V2' = [V2 EXCEPT ![w.lba] = w.page]
    /\ V3' = V3 \ {w}
    /\ V4' = V4
    /\ V5' = V5

A3 ==
  \E outcomes \in [V3 -> CrashOutcomes] :
    /\ V1' = V1
    /\ V2' \in [LBA -> ({NONE} \cup MetaPages \cup LeafPages)]
    /\ \A l \in LBA : V2'[l] \in CrashValues(l, outcomes)
    /\ V3' = {}
    /\ V4' = V4
    /\ V5' = NONE

A4 ==
  /\ V5 = NONE
  /\ ValidMetaSlots # {}
  /\ \E m \in HighestMetaSlots :
       /\ V1' = V1
       /\ V2' = V2
       /\ V3' = V3
       /\ V4' = V4
       /\ V5' = V2[m].root

A5 ==
  /\ V5 = NONE
  /\ ValidMetaSlots = {}
  /\ ValidLeafSlots # {}
  /\ \E l \in HighestLeafSlots :
       /\ V1' = V1
       /\ V2' = V2
       /\ V3' = V3
       /\ V4' = V4
       /\ V5' = l

Next ==
  \/ \E k \in Key : \E d \in Data : A1(k, d)
  \/ A2
  \/ A3
  \/ A4
  \/ A5

Spec == Init /\ [][Next]_vars

O1(k) ==
  IF k \in Key THEN
    IF V5 \in LeafSlots THEN
      IF V2[V5] \in ValidLeafPages THEN
        IF V2[V5].entries[k] # NONE THEN
          [kind |-> "hit", data |-> V2[V5].entries[k]]
        ELSE [kind |-> "miss"]
      ELSE [kind |-> "miss"]
    ELSE [kind |-> "miss"]
  ELSE [kind |-> "miss"]

O2 ==
  \A k \in Key :
    IF O1(k).kind = "hit" THEN O1(k).data \in V1[k] ELSE TRUE

O3 == V4 \in 1..(MaxTxn + 1)

=============================================================================
