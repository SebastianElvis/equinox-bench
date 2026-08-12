------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Key, Data, LBA, MetaSlots, MaxTxn, NONE

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

LeafSlots == LBA \ MetaSlots

Entries == [Key -> (Data \cup {NONE})]

MetaPages ==
    [kind : {"meta"}, txn : 1..MaxTxn, root : LeafSlots, ok : BOOLEAN]

LeafPages ==
    [kind : {"leaf"}, txn : 1..MaxTxn, entries : Entries, ok : BOOLEAN]

Pages == MetaPages \cup LeafPages

MetaWrites == [lba : MetaSlots, page : MetaPages]

LeafWrites == [lba : LeafSlots, page : LeafPages]

Writes == MetaWrites \cup LeafWrites

Outcomes == {"clean", "torn", "drop"}

EmptyEntries == [k \in Key |-> NONE]

IsValidMeta(page) ==
    IF page \in MetaPages THEN page.ok ELSE FALSE

IsValidLeaf(page) ==
    IF page \in LeafPages THEN page.ok ELSE FALSE

ValidMetaSlots == {m \in MetaSlots : IsValidMeta(V2[m])}

ValidLeafSlots == {l \in LeafSlots : IsValidLeaf(V2[l])}

MetaScore(m) ==
    IF IsValidMeta(V2[m]) THEN V2[m].txn ELSE 0

LowestScoreMetaSlots ==
    {m \in MetaSlots : \A n \in MetaSlots : MetaScore(m) <= MetaScore(n)}

NewestValidMetaSlots ==
    {m \in ValidMetaSlots :
        \A n \in ValidMetaSlots : V2[n].txn <= V2[m].txn}

NewestValidLeafSlots ==
    {l \in ValidLeafSlots :
        \A n \in ValidLeafSlots : V2[n].txn <= V2[l].txn}

PendingAddresses == {w.lba : w \in V3}

UnusedLeafSlots ==
    {l \in LeafSlots : /\ V2[l] = NONE
                       /\ l \notin PendingAddresses}

CanUseLoadedRoot ==
    IF V5 = NONE THEN TRUE ELSE IsValidLeaf(V2[V5])

LoadedEntries ==
    IF V5 = NONE THEN EmptyEntries
    ELSE IF IsValidLeaf(V2[V5]) THEN V2[V5].entries
    ELSE EmptyEntries

LeafPage(txn, entries, ok) ==
    [kind |-> "leaf", txn |-> txn, entries |-> entries, ok |-> ok]

MetaPage(txn, root, ok) ==
    [kind |-> "meta", txn |-> txn, root |-> root, ok |-> ok]

TornPage(page) == [page EXCEPT !.ok = FALSE]

ReachedWrites(result, lba) ==
    {w \in V3 : /\ w.lba = lba
                 /\ result[w] \in {"clean", "torn"}}

CrashPage(page, result) ==
    IF result = "torn" THEN TornPage(page) ELSE page

WinningWrite(winners, lba) ==
    CHOOSE w \in winners : w.lba = lba

CrashDisk(result, winners) ==
    [lba \in LBA |->
        IF \E w \in winners : w.lba = lba
        THEN CrashPage(WinningWrite(winners, lba).page,
                       result[WinningWrite(winners, lba)])
        ELSE V2[lba]]

Init ==
    /\ V1 = [k \in Key |-> {}]
    /\ V2 = [l \in LBA |-> NONE]
    /\ V3 = {}
    /\ V4 = 1
    /\ V5 = NONE

A1(k, d) ==
    /\ k \in Key
    /\ d \in Data
    /\ V4 <= MaxTxn
    /\ CanUseLoadedRoot
    /\ UnusedLeafSlots # {}
    /\ \E leaf \in UnusedLeafSlots :
       \E meta \in LowestScoreMetaSlots :
          LET newEntries == [LoadedEntries EXCEPT ![k] = d]
              newLeaf == LeafPage(V4, newEntries, TRUE)
              newMeta == MetaPage(V4, leaf, TRUE)
          IN  /\ V1' = [V1 EXCEPT ![k] = @ \cup {d}]
              /\ V2' = V2
              /\ V3' = V3 \cup
                    {[lba |-> leaf, page |-> newLeaf],
                     [lba |-> meta, page |-> newMeta]}
              /\ V4' = V4 + 1
              /\ V5' = V5

A2 ==
    \E write \in V3 :
        /\ V1' = V1
        /\ V2' = [V2 EXCEPT ![write.lba] = write.page]
        /\ V3' = V3 \ {write}
        /\ V4' = V4
        /\ V5' = V5

A3 ==
    \E result \in [V3 -> Outcomes] :
    \E winners \in SUBSET V3 :
        /\ winners \subseteq {w \in V3 : result[w] \in {"clean", "torn"}}
        /\ \A lba \in LBA :
            IF ReachedWrites(result, lba) = {}
            THEN \A w \in winners : w.lba # lba
            ELSE Cardinality({w \in winners : w.lba = lba}) = 1
        /\ V1' = V1
        /\ V2' = CrashDisk(result, winners)
        /\ V3' = {}
        /\ V4' = V4
        /\ V5' = NONE

A4 ==
    /\ V5 = NONE
    /\ ValidMetaSlots # {}
    /\ \E meta \in NewestValidMetaSlots :
        /\ V1' = V1
        /\ V2' = V2
        /\ V3' = V3
        /\ V4' = V4
        /\ V5' = V2[meta].root

A5 ==
    /\ V5 = NONE
    /\ ValidMetaSlots = {}
    /\ ValidLeafSlots # {}
    /\ \E leaf \in NewestValidLeafSlots :
        /\ V1' = V1
        /\ V2' = V2
        /\ V3' = V3
        /\ V4' = V4
        /\ V5' = leaf

Next ==
    \/ \E k \in Key : \E d \in Data : A1(k, d)
    \/ A2
    \/ A3
    \/ A4
    \/ A5

Spec == Init /\ [][Next]_vars

O1(k) ==
    IF k \notin Key THEN [kind |-> "miss"]
    ELSE IF V5 = NONE THEN [kind |-> "miss"]
    ELSE IF ~IsValidLeaf(V2[V5]) THEN [kind |-> "miss"]
    ELSE IF V2[V5].entries[k] = NONE THEN [kind |-> "miss"]
    ELSE [kind |-> "hit", data |-> V2[V5].entries[k]]

O2 ==
    \A k \in Key :
        LET response == O1(k)
        IN IF response.kind = "hit"
           THEN response.data \in V1[k]
           ELSE TRUE

O3 == V4 \in 1..(MaxTxn + 1)

TypeOK ==
    /\ V1 \in [Key -> SUBSET Data]
    /\ V2 \in [LBA -> (Pages \cup {NONE})]
    /\ V3 \subseteq Writes
    /\ V4 \in 1..(MaxTxn + 1)
    /\ V5 \in (LeafSlots \cup {NONE})

=============================================================================
