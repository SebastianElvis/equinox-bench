---------------------------- MODULE Solution ----------------------------
(* Crash-consistency metadata layer of a copy-on-write B+tree,             *)
(* leaf pages only.                                                        *)
EXTENDS Naturals, FiniteSets

CONSTANTS
    Key, Data, LBA, MetaSlots, MaxTxn, NONE

ASSUME MetaSlots \subseteq LBA /\ Cardinality(MetaSlots) = 2
ASSUME NONE \notin LBA /\ NONE \notin Data /\ NONE \notin Key
ASSUME MaxTxn \in Nat \ {0}

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

LeafAddr == LBA \ MetaSlots

(* -------------------------- Page schemas ------------------------------ *)

MetaPage == [kind : {"meta"}, txn : 1..MaxTxn, root : LeafAddr, ok : BOOLEAN]
LeafPage == [kind : {"leaf"}, txn : 1..MaxTxn,
             entries : [Key -> Data \cup {NONE}], ok : BOOLEAN]
Page == MetaPage \cup LeafPage

TypeOK ==
    /\ V1 \in [Key -> SUBSET Data]
    /\ V2 \in [LBA -> Page \cup {NONE}]
    /\ V3 \subseteq [lba : LBA, page : Page]
    /\ V4 \in 1..(MaxTxn + 1)
    /\ V5 \in LeafAddr \cup {NONE}

(* --------------------------- Helpers ----------------------------------- *)

IsValidMeta(a) == V2[a] # NONE /\ V2[a].kind = "meta" /\ V2[a].ok
IsValidLeaf(a) == V2[a] # NONE /\ V2[a].kind = "leaf" /\ V2[a].ok

(* Score used to pick the meta slot to overwrite: an invalid/absent slot
   always scores lower than any valid txn id (txn ids start at 1). *)
MetaScore(slot) == IF IsValidMeta(slot) THEN V2[slot].txn ELSE 0

TargetSlot == CHOOSE slot \in MetaSlots :
                \A t \in MetaSlots : MetaScore(slot) <= MetaScore(t)

CurrentEntries ==
    IF V5 = NONE \/ ~IsValidLeaf(V5)
    THEN [k \in Key |-> NONE]
    ELSE V2[V5].entries

(* ------------------------------ Init ------------------------------------ *)

Init ==
    /\ V1 = [k \in Key |-> {}]
    /\ V2 = [a \in LBA |-> NONE]
    /\ V3 = {}
    /\ V4 = 1
    /\ V5 = NONE

(* ---------------------------- Actions ------------------------------------ *)

A1(k, d) ==
    LET freshAddrs == {a \in LeafAddr :
                          V2[a] = NONE /\ ~ \E w \in V3 : w.lba = a}
    IN  /\ V4 <= MaxTxn
        /\ freshAddrs # {}
        /\ ~ \E w \in V3 : w.lba = TargetSlot
        /\ \E addr \in freshAddrs :
             LET newEntries == [CurrentEntries EXCEPT ![k] = d]
                 leafPage == [kind |-> "leaf", txn |-> V4,
                              entries |-> newEntries, ok |-> TRUE]
                 metaPage == [kind |-> "meta", txn |-> V4,
                              root |-> addr, ok |-> TRUE]
             IN V3' = V3 \cup {[lba |-> addr, page |-> leafPage],
                                [lba |-> TargetSlot, page |-> metaPage]}
        /\ V1' = [V1 EXCEPT ![k] = V1[k] \cup {d}]
        /\ V4' = V4 + 1
        /\ UNCHANGED <<V2, V5>>

A2 ==
    /\ \E w \in V3 :
         /\ V3' = V3 \ {w}
         /\ V2' = [V2 EXCEPT ![w.lba] = w.page]
    /\ UNCHANGED <<V1, V4, V5>>

A3 ==
    /\ \E outcome \in [V3 -> {"clean", "torn", "drop"}] :
         V2' = [a \in LBA |->
                  IF \E w \in V3 : w.lba = a /\ outcome[w] \in {"clean", "torn"}
                  THEN LET w == CHOOSE w \in V3 :
                                  w.lba = a /\ outcome[w] \in {"clean", "torn"}
                       IN  IF outcome[w] = "clean"
                           THEN w.page
                           ELSE [w.page EXCEPT !.ok = FALSE]
                  ELSE V2[a]]
    /\ V3' = {}
    /\ V5' = NONE
    /\ UNCHANGED <<V1, V4>>

A4 ==
    /\ V5 = NONE
    /\ \E slot \in MetaSlots : IsValidMeta(slot)
    /\ LET validSlots == {slot \in MetaSlots : IsValidMeta(slot)}
           chosen == CHOOSE slot \in validSlots :
                        \A t \in validSlots : V2[slot].txn >= V2[t].txn
       IN V5' = V2[chosen].root
    /\ UNCHANGED <<V1, V2, V3, V4>>

A5 ==
    /\ V5 = NONE
    /\ \A slot \in MetaSlots : ~IsValidMeta(slot)
    /\ \E a \in LeafAddr : IsValidLeaf(a)
    /\ LET validLeaves == {a \in LeafAddr : IsValidLeaf(a)}
           chosen == CHOOSE a \in validLeaves :
                        \A b \in validLeaves : V2[a].txn >= V2[b].txn
       IN V5' = chosen
    /\ UNCHANGED <<V1, V2, V3, V4>>

Next ==
    \/ \E k \in Key, d \in Data : A1(k, d)
    \/ A2
    \/ A3
    \/ A4
    \/ A5

Spec == Init /\ [][Next]_vars

(* ---------------------------- Observations ------------------------------- *)

O1(k) ==
    IF V5 = NONE \/ ~IsValidLeaf(V5) \/ V2[V5].entries[k] = NONE
    THEN [kind |-> "miss"]
    ELSE [kind |-> "hit", data |-> V2[V5].entries[k]]

O2 == \A k \in Key : LET r == O1(k) IN r.kind = "hit" => r.data \in V1[k]

O3 == V4 <= MaxTxn + 1

=============================================================================
