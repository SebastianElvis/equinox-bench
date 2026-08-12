------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Key, Data, LBA, MetaSlots, MaxTxn, NONE

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

ASSUME /\ IsFiniteSet(Key)
       /\ IsFiniteSet(Data)
       /\ IsFiniteSet(LBA)
       /\ MetaSlots \subseteq LBA
       /\ Cardinality(MetaSlots) = 2
       /\ MaxTxn \in Nat
       /\ NONE \notin (Key \cup Data \cup LBA)

LeafSlots == LBA \ MetaSlots
TxnIds    == 1..MaxTxn

EmptyEntries == [k \in Key |-> NONE]
EntryMaps    == [Key -> (Data \cup {NONE})]

MetaPage(t, r, valid) ==
    [kind |-> "meta", txn |-> t, root |-> r, ok |-> valid]

LeafPage(t, entries, valid) ==
    [kind |-> "leaf", txn |-> t, entries |-> entries, ok |-> valid]

MetaPages ==
    {MetaPage(t, r, valid) :
        t \in TxnIds, r \in LeafSlots, valid \in BOOLEAN}

LeafPages ==
    {LeafPage(t, entries, valid) :
        t \in TxnIds, entries \in EntryMaps, valid \in BOOLEAN}

AllPages == MetaPages \cup LeafPages

Write(l, p) == [lba |-> l, page |-> p]

MetaWrites ==
    {Write(l, p) : l \in MetaSlots, p \in MetaPages}

LeafWrites ==
    {Write(l, p) : l \in LeafSlots, p \in LeafPages}

WriteRecords == MetaWrites \cup LeafWrites

ValidMetaSlots ==
    {l \in MetaSlots :
        \E t \in TxnIds, root \in LeafSlots :
            V2[l] = MetaPage(t, root, TRUE)}

ValidLeafSlots ==
    {l \in LeafSlots :
        \E t \in TxnIds, entries \in EntryMaps :
            V2[l] = LeafPage(t, entries, TRUE)}

MetaScore(l) ==
    IF l \in ValidMetaSlots THEN V2[l].txn ELSE 0

TornPage(p) == [p EXCEPT !.ok = FALSE]

TypeOK ==
    /\ V1 \in [Key -> SUBSET Data]
    /\ V2 \in [LBA -> (AllPages \cup {NONE})]
    /\ \A l \in MetaSlots : V2[l] \in MetaPages \cup {NONE}
    /\ \A l \in LeafSlots : V2[l] \in LeafPages \cup {NONE}
    /\ V3 \subseteq WriteRecords
    /\ \A w1, w2 \in V3 : w1.lba = w2.lba => w1 = w2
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
    /\ V4 <= MaxTxn
    /\ V3 = {}
    /\ V5 = NONE \/ V5 \in ValidLeafSlots
    /\ \E leaf \in LeafSlots :
        /\ V2[leaf] = NONE
        /\ \E meta \in MetaSlots :
            /\ \A other \in MetaSlots :
                MetaScore(meta) <= MetaScore(other)
            /\ LET oldEntries ==
                       IF V5 = NONE
                       THEN EmptyEntries
                       ELSE V2[V5].entries
                   newEntries == [oldEntries EXCEPT ![k] = d]
                   newLeaf == LeafPage(V4, newEntries, TRUE)
                   newMeta == MetaPage(V4, leaf, TRUE)
               IN /\ V1' = [V1 EXCEPT ![k] = @ \cup {d}]
                  /\ V2' = V2
                  /\ V3' = {Write(leaf, newLeaf), Write(meta, newMeta)}
                  /\ V4' = V4 + 1
                  /\ V5' = V5

A2 ==
    /\ V3 # {}
    /\ \E w \in V3 :
        /\ V2' = [V2 EXCEPT ![w.lba] = w.page]
        /\ V3' = V3 \ {w}
        /\ UNCHANGED <<V1, V4, V5>>

CrashResults == {"clean", "torn", "drop"}

CrashDisk(result) ==
    [l \in LBA |->
        IF \E w \in V3 : w.lba = l /\ result[w] # "drop"
        THEN LET w == CHOOSE pending \in V3 :
                          pending.lba = l /\ result[pending] # "drop"
             IN IF result[w] = "clean"
                THEN w.page
                ELSE TornPage(w.page)
        ELSE V2[l]]

A3 ==
    \E result \in [V3 -> CrashResults] :
        /\ V1' = V1
        /\ V2' = CrashDisk(result)
        /\ V3' = {}
        /\ V4' = V4
        /\ V5' = NONE

A4 ==
    /\ V5 = NONE
    /\ ValidMetaSlots # {}
    /\ \E meta \in ValidMetaSlots :
        /\ \A other \in ValidMetaSlots :
            V2[other].txn <= V2[meta].txn
        /\ V5' = V2[meta].root
        /\ UNCHANGED <<V1, V2, V3, V4>>

A5 ==
    /\ V5 = NONE
    /\ ValidMetaSlots = {}
    /\ ValidLeafSlots # {}
    /\ \E leaf \in ValidLeafSlots :
        /\ \A other \in ValidLeafSlots :
            V2[other].txn <= V2[leaf].txn
        /\ V5' = leaf
        /\ UNCHANGED <<V1, V2, V3, V4>>

O1(k) ==
    IF k \notin Key \/ V5 = NONE
    THEN [kind |-> "miss"]
    ELSE IF V5 \notin ValidLeafSlots
         THEN [kind |-> "miss"]
         ELSE IF V2[V5].entries[k] = NONE
              THEN [kind |-> "miss"]
              ELSE [kind |-> "hit", data |-> V2[V5].entries[k]]

O2 ==
    \A k \in Key :
        O1(k) = [kind |-> "miss"]
        \/ \E d \in V1[k] : O1(k) = [kind |-> "hit", data |-> d]

O3 == V4 <= MaxTxn + 1

Next ==
    \/ \E k \in Key, d \in Data : A1(k, d)
    \/ A2
    \/ A3
    \/ A4
    \/ A5

Spec == Init /\ [][Next]_vars

=============================================================================
