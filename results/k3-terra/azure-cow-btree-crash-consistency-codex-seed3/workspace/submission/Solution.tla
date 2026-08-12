------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Key, Data, LBA, MetaSlots, MaxTxn, NONE

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

LeafSlots == LBA \ MetaSlots

EntryMaps == [Key -> (Data \cup {NONE})]

EmptyEntries == [k \in Key |-> NONE]

TxnIds == 1..MaxTxn

MetaPage(t, r, b) ==
    [kind |-> "meta", txn |-> t, root |-> r, ok |-> b]

LeafPage(t, e, b) ==
    [kind |-> "leaf", txn |-> t, entries |-> e, ok |-> b]

MetaPages ==
    {MetaPage(t, r, b) :
        t \in TxnIds, r \in LeafSlots, b \in BOOLEAN}

LeafPages ==
    {LeafPage(t, e, b) :
        t \in TxnIds, e \in EntryMaps, b \in BOOLEAN}

ValidMetaPages == {p \in MetaPages : p.ok = TRUE}

ValidLeafPages == {p \in LeafPages : p.ok = TRUE}

MetaWrites ==
    {[lba |-> l, page |-> p] :
        l \in MetaSlots, p \in ValidMetaPages}

LeafWrites ==
    {[lba |-> l, page |-> p] :
        l \in LeafSlots, p \in ValidLeafPages}

WriteRecords == MetaWrites \cup LeafWrites

FaultResults == {"clean", "torn", "drop"}

ValidMetaAt(m) == V2[m] \in ValidMetaPages

ValidLeafAt(l) == V2[l] \in ValidLeafPages

MetaScore(m) ==
    IF ValidMetaAt(m) THEN V2[m].txn ELSE 0

LowestMetaSlots ==
    {m \in MetaSlots :
        \A n \in MetaSlots : MetaScore(m) <= MetaScore(n)}

NewestMetaSlots ==
    {m \in MetaSlots :
        /\ ValidMetaAt(m)
        /\ \A n \in MetaSlots :
              ValidMetaAt(n) => V2[n].txn <= V2[m].txn}

NoValidMeta == \A m \in MetaSlots : ~ValidMetaAt(m)

NewestLeafSlots ==
    {l \in LeafSlots :
        /\ ValidLeafAt(l)
        /\ \A q \in LeafSlots :
              ValidLeafAt(q) => V2[q].txn <= V2[l].txn}

PendingAt(l) == \E w \in V3 : w.lba = l

FreeLeafSlots ==
    {l \in LeafSlots :
        /\ V2[l] = NONE
        /\ ~PendingAt(l)}

LoadedEntries ==
    IF V5 \in LeafSlots
    THEN IF ValidLeafAt(V5) THEN V2[V5].entries ELSE EmptyEntries
    ELSE EmptyEntries

TornPage(p) == [p EXCEPT !.ok = FALSE]

Miss == [kind |-> "miss"]

Hit(d) == [kind |-> "hit", data |-> d]

Init ==
    /\ V1 = [k \in Key |-> {}]
    /\ V2 = [l \in LBA |-> NONE]
    /\ V3 = {}
    /\ V4 = 1
    /\ V5 = NONE

A1(k, d) ==
    /\ k \in Key
    /\ d \in Data
    /\ V4 \in TxnIds
    /\ FreeLeafSlots # {}
    /\ \E l \in FreeLeafSlots :
       \E m \in LowestMetaSlots :
          /\ V1' = [V1 EXCEPT ![k] = V1[k] \cup {d}]
          /\ V2' = V2
          /\ V3' = V3 \cup
                {[lba |-> l,
                  page |-> LeafPage(V4,
                                      [LoadedEntries EXCEPT ![k] = d],
                                      TRUE)],
                 [lba |-> m,
                  page |-> MetaPage(V4, l, TRUE)]}
          /\ V4' = V4 + 1
          /\ UNCHANGED V5

A2 ==
    \E w \in V3 :
        /\ V2' = [V2 EXCEPT ![w.lba] = w.page]
        /\ V3' = V3 \ {w}
        /\ UNCHANGED <<V1, V4, V5>>

A3 ==
    \E outcome \in [V3 -> FaultResults] :
    \E last \in [LBA -> (V3 \cup {NONE})] :
        /\ \A l \in LBA :
              IF last[l] = NONE
              THEN \A w \in V3 :
                       (w.lba # l) \/ (outcome[w] = "drop")
              ELSE /\ last[l] \in V3
                   /\ last[l].lba = l
                   /\ outcome[last[l]] # "drop"
        /\ V2' =
              [l \in LBA |->
                  IF last[l] = NONE
                  THEN V2[l]
                  ELSE IF outcome[last[l]] = "clean"
                       THEN last[l].page
                       ELSE TornPage(last[l].page)]
        /\ V3' = {}
        /\ UNCHANGED <<V1, V4>>
        /\ V5' = NONE

A4 ==
    /\ V5 = NONE
    /\ NewestMetaSlots # {}
    /\ \E m \in NewestMetaSlots :
        /\ V5' = V2[m].root
        /\ UNCHANGED <<V1, V2, V3, V4>>

A5 ==
    /\ V5 = NONE
    /\ NoValidMeta
    /\ NewestLeafSlots # {}
    /\ \E l \in NewestLeafSlots :
        /\ V5' = l
        /\ UNCHANGED <<V1, V2, V3, V4>>

Next ==
    \/ \E k \in Key : \E d \in Data : A1(k, d)
    \/ A2
    \/ A3
    \/ A4
    \/ A5

Spec == Init /\ [][Next]_vars

O1(k) ==
    IF k \notin Key
    THEN Miss
    ELSE IF V5 \notin LeafSlots
         THEN Miss
         ELSE IF ~ValidLeafAt(V5)
              THEN Miss
              ELSE IF V2[V5].entries[k] = NONE
                   THEN Miss
                   ELSE Hit(V2[V5].entries[k])

O2 ==
    \A k \in Key :
        IF O1(k).kind = "hit"
        THEN O1(k).data \in V1[k]
        ELSE TRUE

O3 == V4 \in 1..(MaxTxn + 1)

TypeOK ==
    /\ V1 \in [Key -> SUBSET Data]
    /\ V2 \in [LBA -> (MetaPages \cup LeafPages \cup {NONE})]
    /\ \A m \in MetaSlots : V2[m] \in (MetaPages \cup {NONE})
    /\ \A l \in LeafSlots : V2[l] \in (LeafPages \cup {NONE})
    /\ V3 \subseteq WriteRecords
    /\ V4 \in 1..(MaxTxn + 1)
    /\ V5 \in (LeafSlots \cup {NONE})

=============================================================================
