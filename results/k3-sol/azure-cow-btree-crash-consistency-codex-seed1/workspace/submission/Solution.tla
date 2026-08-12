----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Key, Data, LBA, MetaSlots, MaxTxn, NONE

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

ASSUME
    /\ IsFiniteSet(Key)
    /\ IsFiniteSet(Data)
    /\ IsFiniteSet(LBA)
    /\ MetaSlots \subseteq LBA
    /\ Cardinality(MetaSlots) = 2
    /\ MaxTxn \in Nat \ {0}
    /\ NONE \notin (Key \cup Data \cup LBA)

LeafSlots == LBA \ MetaSlots
TxnIds == 1..MaxTxn
EntryMaps == [Key -> (Data \cup {NONE})]

MetaPages ==
    [kind : {"meta"}, txn : TxnIds, root : LeafSlots, ok : BOOLEAN]

LeafPages ==
    [kind : {"leaf"}, txn : TxnIds, entries : EntryMaps, ok : BOOLEAN]

ValidMetaPages ==
    [kind : {"meta"}, txn : TxnIds, root : LeafSlots, ok : {TRUE}]

ValidLeafPages ==
    [kind : {"leaf"}, txn : TxnIds, entries : EntryMaps, ok : {TRUE}]

Writes ==
    [lba : MetaSlots, page : MetaPages]
    \cup [lba : LeafSlots, page : LeafPages]

ValidMetaSlots ==
    {m \in MetaSlots : V2[m] \in ValidMetaPages}

ValidLeafSlots ==
    {l \in LeafSlots : V2[l] \in ValidLeafPages}

EmptyEntries == [k \in Key |-> NONE]

CurrentEntries ==
    IF V5 \in ValidLeafSlots
    THEN V2[V5].entries
    ELSE EmptyEntries

MetaScore(m) ==
    IF m \in ValidMetaSlots THEN V2[m].txn ELSE 0

UnusedLeaf(l) ==
    /\ l \in LeafSlots
    /\ V2[l] = NONE
    /\ ~\E w \in V3 : w.lba = l

TypeOK ==
    /\ V1 \in [Key -> SUBSET Data]
    /\ V2 \in [LBA -> (MetaPages \cup LeafPages \cup {NONE})]
    /\ \A m \in MetaSlots : V2[m] \in MetaPages \cup {NONE}
    /\ \A l \in LeafSlots : V2[l] \in LeafPages \cup {NONE}
    /\ V3 \in SUBSET Writes
    /\ V4 \in 1..(MaxTxn + 1)
    /\ V5 \in LeafSlots \cup {NONE}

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
    /\ \E leaf \in LeafSlots :
        /\ UnusedLeaf(leaf)
        /\ \E meta \in MetaSlots :
            /\ \A other \in MetaSlots :
                MetaScore(meta) <= MetaScore(other)
            /\ LET newEntries == [CurrentEntries EXCEPT ![k] = d]
                   leafPage == [kind |-> "leaf",
                                txn |-> V4,
                                entries |-> newEntries,
                                ok |-> TRUE]
                   metaPage == [kind |-> "meta",
                                txn |-> V4,
                                root |-> leaf,
                                ok |-> TRUE]
               IN V3' = V3
                    \cup {[lba |-> leaf, page |-> leafPage],
                          [lba |-> meta, page |-> metaPage]}
    /\ V1' = [V1 EXCEPT ![k] = @ \cup {d}]
    /\ V4' = V4 + 1
    /\ UNCHANGED <<V2, V5>>

A2 ==
    /\ V3 # {}
    /\ \E w \in V3 :
        /\ V2' = [V2 EXCEPT ![w.lba] = w.page]
        /\ V3' = V3 \ {w}
    /\ UNCHANGED <<V1, V4, V5>>

CrashOutcomes == {"clean", "torn", "drop"}

ReachedWrites(l, outcome) ==
    {w \in V3 : w.lba = l /\ outcome[w] # "drop"}

CrashPage(w, outcome) ==
    IF outcome[w] = "torn"
    THEN [w.page EXCEPT !.ok = FALSE]
    ELSE w.page

A3 ==
    \E outcome \in [V3 -> CrashOutcomes] :
        /\ V2' =
            [l \in LBA |->
                LET reached == ReachedWrites(l, outcome)
                IN IF reached = {}
                   THEN V2[l]
                   ELSE LET w == CHOOSE write \in reached : TRUE
                        IN CrashPage(w, outcome)]
        /\ V3' = {}
        /\ V5' = NONE
        /\ UNCHANGED <<V1, V4>>

A4 ==
    /\ V5 = NONE
    /\ ValidMetaSlots # {}
    /\ \E meta \in ValidMetaSlots :
        /\ \A other \in ValidMetaSlots :
            V2[other].txn <= V2[meta].txn
        /\ V5' = V2[meta].root
    /\ UNCHANGED <<V1, V2, V3, V4>>

A5 ==
    /\ ValidMetaSlots = {}
    /\ ValidLeafSlots # {}
    /\ \E leaf \in ValidLeafSlots :
        /\ \A other \in ValidLeafSlots :
            V2[other].txn <= V2[leaf].txn
        /\ V5' = leaf
    /\ UNCHANGED <<V1, V2, V3, V4>>

O1(k) ==
    IF k \notin Key \/ V5 \notin ValidLeafSlots
       \/ V2[V5].entries[k] = NONE
    THEN [kind |-> "miss"]
    ELSE [kind |-> "hit", data |-> V2[V5].entries[k]]

O2 ==
    \A k \in Key :
        O1(k) = [kind |-> "miss"]
        \/ \E d \in V1[k] : O1(k) = [kind |-> "hit", data |-> d]

O3 == V4 <= MaxTxn + 1

Next ==
    \/ \E k \in Key : \E d \in Data : A1(k, d)
    \/ A2
    \/ A3
    \/ A4
    \/ A5

Spec == Init /\ [][Next]_vars

=============================================================================
