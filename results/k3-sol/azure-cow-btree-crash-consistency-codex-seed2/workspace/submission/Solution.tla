------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Key, Data, LBA, MetaSlots, MaxTxn, NONE

ASSUME /\ IsFiniteSet(Key)
       /\ IsFiniteSet(Data)
       /\ IsFiniteSet(LBA)
       /\ MetaSlots \subseteq LBA
       /\ Cardinality(MetaSlots) = 2
       /\ MaxTxn \in Nat
       /\ NONE \notin (Key \cup Data \cup LBA)

VARIABLES V1, V2, V3, V4, V5

LOCAL vars == <<V1, V2, V3, V4, V5>>

LOCAL LeafSlots == LBA \ MetaSlots
LOCAL EmptyEntries == [k \in Key |-> NONE]
LOCAL EntryMaps == [Key -> (Data \cup {NONE})]

LOCAL MetaPages ==
    [kind : {"meta"}, txn : 1..MaxTxn, root : LeafSlots, ok : BOOLEAN]

LOCAL LeafPages ==
    [kind : {"leaf"}, txn : 1..MaxTxn, entries : EntryMaps, ok : BOOLEAN]

LOCAL ValidMetaPages == {p \in MetaPages : p.ok = TRUE}
LOCAL ValidLeafPages == {p \in LeafPages : p.ok = TRUE}

LOCAL MetaScore(m) ==
    IF V2[m] \in ValidMetaPages THEN V2[m].txn ELSE 0

LOCAL LoadedPage ==
    IF V5 \in LeafSlots THEN V2[V5] ELSE NONE

LOCAL CurrentEntries ==
    IF LoadedPage \in ValidLeafPages
    THEN LoadedPage.entries
    ELSE EmptyEntries

LOCAL Invalidate(page) == [page EXCEPT !.ok = FALSE]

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
    /\ \E leaf \in LeafSlots:
        /\ V2[leaf] = NONE
        /\ ~\E write \in V3 : write.lba = leaf
        /\ \E meta \in MetaSlots:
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
               IN /\ V3' = V3 \cup
                         {[lba |-> leaf, page |-> leafPage],
                          [lba |-> meta, page |-> metaPage]}
                  /\ V1' = [V1 EXCEPT ![k] = @ \cup {d}]
                  /\ V4' = V4 + 1
                  /\ UNCHANGED <<V2, V5>>

A2 ==
    \E write \in V3:
        /\ V2' = [V2 EXCEPT ![write.lba] = write.page]
        /\ V3' = V3 \ {write}
        /\ UNCHANGED <<V1, V4, V5>>

A3 ==
    \E result \in [V3 -> {"clean", "torn", "drop"}]:
        \E last \in [LBA -> (V3 \cup {NONE})]:
            /\ \A l \in LBA:
                LET reached ==
                        {write \in V3 :
                            /\ write.lba = l
                            /\ result[write] # "drop"}
                IN IF reached = {}
                   THEN last[l] = NONE
                   ELSE last[l] \in reached
            /\ V2' =
                [l \in LBA |->
                    IF last[l] = NONE
                    THEN V2[l]
                    ELSE IF result[last[l]] = "clean"
                         THEN last[l].page
                         ELSE Invalidate(last[l].page)]
            /\ V3' = {}
            /\ V5' = NONE
            /\ UNCHANGED <<V1, V4>>

A4 ==
    /\ V5 = NONE
    /\ \E meta \in MetaSlots:
        /\ V2[meta] \in ValidMetaPages
        /\ \A other \in MetaSlots:
            V2[other] \in ValidMetaPages =>
                V2[other].txn <= V2[meta].txn
        /\ V5' = V2[meta].root
        /\ UNCHANGED <<V1, V2, V3, V4>>

A5 ==
    /\ V5 = NONE
    /\ \A meta \in MetaSlots : V2[meta] \notin ValidMetaPages
    /\ \E leaf \in LeafSlots:
        /\ V2[leaf] \in ValidLeafPages
        /\ \A other \in LeafSlots:
            V2[other] \in ValidLeafPages =>
                V2[other].txn <= V2[leaf].txn
        /\ V5' = leaf
        /\ UNCHANGED <<V1, V2, V3, V4>>

Next ==
    \/ \E k \in Key, d \in Data : A1(k, d)
    \/ A2
    \/ A3
    \/ A4
    \/ A5

Spec == Init /\ [][Next]_vars

O1(k) ==
    IF k \notin Key \/ LoadedPage \notin ValidLeafPages
    THEN [kind |-> "miss"]
    ELSE IF LoadedPage.entries[k] = NONE
         THEN [kind |-> "miss"]
         ELSE [kind |-> "hit", data |-> LoadedPage.entries[k]]

O2 ==
    \A k \in Key:
        O1(k) \in
            ({[kind |-> "miss"]} \cup
             {[kind |-> "hit", data |-> d] : d \in V1[k]})

O3 == V4 <= MaxTxn + 1

=============================================================================
