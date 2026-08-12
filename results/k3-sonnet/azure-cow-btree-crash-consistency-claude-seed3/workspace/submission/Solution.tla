---------------------------- MODULE Solution ----------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Key, Data, LBA, MetaSlots, MaxTxn, NONE

ASSUME /\ MetaSlots \subseteq LBA
       /\ Cardinality(MetaSlots) = 2
       /\ NONE \notin LBA
       /\ NONE \notin Data
       /\ NONE \notin Key
       /\ MaxTxn \in Nat \ {0}

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

LeafSlots == LBA \ MetaSlots

\* -------------------------------------------------------------------
\* Helpers over the durable platter V2.

IsValidMeta(a) ==
    /\ a \in MetaSlots
    /\ V2[a] # NONE
    /\ V2[a].kind = "meta"
    /\ V2[a].ok

IsValidLeaf(a) ==
    /\ a \in LeafSlots
    /\ V2[a] # NONE
    /\ V2[a].kind = "leaf"
    /\ V2[a].ok

\* The "valid transaction score" of a meta slot: its txn if it holds a
\* checksum-valid durable meta page, otherwise 0 (below every real txn,
\* since transaction numbers start at 1).
MetaScore(m) == IF IsValidMeta(m) THEN V2[m].txn ELSE 0

\* The entries of the leaf currently loaded as root, or an all-absent map
\* when no root is loaded or the loaded root leaf is invalid.
CurrentEntries ==
    IF V5 = NONE \/ ~IsValidLeaf(V5)
    THEN [k2 \in Key |-> NONE]
    ELSE V2[V5].entries

\* -------------------------------------------------------------------
\* Initial state.

Init ==
    /\ V1 = [k \in Key |-> {}]
    /\ V2 = [a \in LBA |-> NONE]
    /\ V3 = {}
    /\ V4 = 1
    /\ V5 = NONE

\* -------------------------------------------------------------------
\* Transitions.

A1(k, d) ==
    /\ V4 <= MaxTxn
    /\ \E leafAddr \in LeafSlots :
        /\ V2[leafAddr] = NONE
        /\ ~ \E w \in V3 : w.lba = leafAddr
        /\ \E metaSlot \in MetaSlots :
            /\ \A m2 \in MetaSlots : MetaScore(metaSlot) <= MetaScore(m2)
            /\ LET newEntries == [CurrentEntries EXCEPT ![k] = d]
                   newLeaf == [kind |-> "leaf", txn |-> V4, entries |-> newEntries, ok |-> TRUE]
                   newMeta == [kind |-> "meta", txn |-> V4, root |-> leafAddr, ok |-> TRUE]
               IN
                   /\ V3' = V3 \cup {[lba |-> leafAddr, page |-> newLeaf],
                                      [lba |-> metaSlot, page |-> newMeta]}
                   /\ V1' = [V1 EXCEPT ![k] = V1[k] \cup {d}]
                   /\ V4' = V4 + 1
                   /\ UNCHANGED <<V2, V5>>

A2 ==
    \E w \in V3 :
        /\ V2' = [V2 EXCEPT ![w.lba] = w.page]
        /\ V3' = V3 \ {w}
        /\ UNCHANGED <<V1, V4, V5>>

A3 ==
    \E outcome \in [V3 -> {"clean", "torn", "drop"}] :
        /\ V2' = [a \in LBA |->
                    IF \E w \in V3 : w.lba = a
                    THEN LET w == CHOOSE w2 \in V3 : w2.lba = a
                         IN CASE outcome[w] = "clean" -> w.page
                              [] outcome[w] = "torn"  -> [w.page EXCEPT !.ok = FALSE]
                              [] outcome[w] = "drop"  -> V2[a]
                    ELSE V2[a]]
        /\ V3' = {}
        /\ V5' = NONE
        /\ UNCHANGED <<V1, V4>>

A4 ==
    /\ V5 = NONE
    /\ \E m \in MetaSlots : IsValidMeta(m)
    /\ \E m \in MetaSlots :
        /\ IsValidMeta(m)
        /\ \A m2 \in MetaSlots : IsValidMeta(m2) => V2[m].txn >= V2[m2].txn
        /\ V5' = V2[m].root
    /\ UNCHANGED <<V1, V2, V3, V4>>

A5 ==
    /\ V5 = NONE
    /\ \A m \in MetaSlots : ~IsValidMeta(m)
    /\ \E a \in LeafSlots : IsValidLeaf(a)
    /\ \E a \in LeafSlots :
        /\ IsValidLeaf(a)
        /\ \A a2 \in LeafSlots : IsValidLeaf(a2) => V2[a].txn >= V2[a2].txn
        /\ V5' = a
    /\ UNCHANGED <<V1, V2, V3, V4>>

Next ==
    \/ \E k \in Key, d \in Data : A1(k, d)
    \/ A2
    \/ A3
    \/ A4
    \/ A5

Spec == Init /\ [][Next]_vars

\* -------------------------------------------------------------------
\* Observation and properties.

O1(k) ==
    IF V5 = NONE \/ ~IsValidLeaf(V5)
    THEN [kind |-> "miss"]
    ELSE IF V2[V5].entries[k] = NONE
         THEN [kind |-> "miss"]
         ELSE [kind |-> "hit", data |-> V2[V5].entries[k]]

O2 == \A k \in Key : (O1(k).kind = "hit") => (O1(k).data \in V1[k])

O3 == V4 <= MaxTxn + 1

=============================================================================
