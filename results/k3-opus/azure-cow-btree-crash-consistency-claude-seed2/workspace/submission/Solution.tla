---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* Crash-consistency metadata layer of a copy-on-write B+tree that uses    *)
(* leaf pages only.                                                        *)
(*                                                                         *)
(*   V1 : key |-> set of every value successfully committed for that key   *)
(*   V2 : lba |-> the page on the platter, or NONE when unwritten          *)
(*   V3 : set of [lba |-> l, page |-> p] issued, not-yet-durable writes    *)
(*   V4 : next transaction number                                          *)
(*   V5 : recovered (loaded) leaf address, or NONE when no root is loaded  *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Key, Data, LBA, MetaSlots, MaxTxn, NONE

ASSUME MetaSlots \subseteq LBA
ASSUME Cardinality(MetaSlots) = 2
ASSUME MaxTxn \in Nat

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

(***************************************************************************)
(* Addresses.  Every address that is not a metadata slot is a leaf slot.   *)
(***************************************************************************)
LeafSlots == LBA \ MetaSlots

(***************************************************************************)
(* Page schemas.  "ok" is the checksum-valid flag; "entries" is the total  *)
(* map from keys to a value or the absent sentinel.                        *)
(***************************************************************************)
EntryMaps == [Key -> Data \cup {NONE}]

EmptyEntries == [k \in Key |-> NONE]

MetaPage(t, r, b) == [kind |-> "meta", txn |-> t, root |-> r, ok |-> b]

LeafPage(t, e, b) == [kind |-> "leaf", txn |-> t, entries |-> e, ok |-> b]

MetaPages == [kind : {"meta"}, txn : 1..MaxTxn, root : LBA, ok : BOOLEAN]

LeafPages == [kind : {"leaf"}, txn : 1..MaxTxn, entries : EntryMaps,
              ok : BOOLEAN]

Pages == MetaPages \cup LeafPages

Writes == [lba : LBA, page : Pages]

(***************************************************************************)
(* Crash outcomes for a single pending page write.                         *)
(***************************************************************************)
Outcomes == {"clean", "torn", "drop"}

(***************************************************************************)
(* Durable-page predicates.  Checksums detect every torn page, so a page   *)
(* is usable exactly when it is present and its ok flag is set.            *)
(***************************************************************************)
IsValidMeta(l) ==
    /\ V2[l] # NONE
    /\ V2[l].kind = "meta"
    /\ V2[l].ok

IsValidLeaf(l) ==
    /\ V2[l] # NONE
    /\ V2[l].kind = "leaf"
    /\ V2[l].ok

SomeValidMeta == \E m \in MetaSlots : IsValidMeta(m)

(***************************************************************************)
(* The transaction score of a metadata slot: the transaction number of the *)
(* durable page it holds when that page is a checksum-valid meta page, and *)
(* 0 (the lowest possible score) otherwise.  A new metadata page is        *)
(* written into a slot of minimal score, which toggles between the two     *)
(* slots and always preserves the newest durable metadata.                 *)
(***************************************************************************)
MetaScore(m) == IF IsValidMeta(m) THEN V2[m].txn ELSE 0

(***************************************************************************)
(* The entries currently visible through the loaded root.                  *)
(***************************************************************************)
LoadedEntries ==
    IF V5 = NONE THEN EmptyEntries
    ELSE IF IsValidLeaf(V5) THEN V2[V5].entries
    ELSE EmptyEntries

(***************************************************************************)
(* Type correctness.                                                       *)
(***************************************************************************)
TypeOK ==
    /\ V1 \in [Key -> SUBSET Data]
    /\ V2 \in [LBA -> Pages \cup {NONE}]
    /\ V3 \subseteq Writes
    /\ V4 \in 1..(MaxTxn + 1)
    /\ V5 \in LBA \cup {NONE}

(***************************************************************************)
(* Initially the commit history is empty, every address is unwritten,      *)
(* there are no in-flight writes, the next transaction is 1, and no root   *)
(* is loaded.                                                              *)
(***************************************************************************)
Init ==
    /\ V1 = [k \in Key |-> {}]
    /\ V2 = [l \in LBA |-> NONE]
    /\ V3 = {}
    /\ V4 = 1
    /\ V5 = NONE

(***************************************************************************)
(* A1(k, d): a successful cache fault.  A fresh leaf page carrying the     *)
(* loaded entries updated at key k is created, together with a metadata    *)
(* page that points at it and is placed in the durable metadata slot of    *)
(* lowest valid transaction score.  Both writes are queued; the device is  *)
(* free to persist them independently and in any order.                    *)
(***************************************************************************)
A1(k, d) ==
    /\ V4 =< MaxTxn
    /\ \E l \in LeafSlots :
         /\ V2[l] = NONE
         /\ \A w \in V3 : w.lba # l
         /\ \E m \in MetaSlots :
              /\ \A n \in MetaSlots : MetaScore(m) =< MetaScore(n)
              /\ LET newLeaf == LeafPage(V4, [LoadedEntries EXCEPT ![k] = d],
                                         TRUE)
                     newMeta == MetaPage(V4, l, TRUE)
                 IN V3' = V3 \cup { [lba |-> l, page |-> newLeaf],
                                    [lba |-> m, page |-> newMeta] }
    /\ V1' = [V1 EXCEPT ![k] = @ \cup {d}]
    /\ V4' = V4 + 1
    /\ UNCHANGED <<V2, V5>>

(***************************************************************************)
(* A2: the device makes one pending write durable.                         *)
(***************************************************************************)
A2 ==
    /\ \E w \in V3 :
         /\ V2' = [V2 EXCEPT ![w.lba] = w.page]
         /\ V3' = V3 \ {w}
    /\ UNCHANGED <<V1, V4, V5>>

(***************************************************************************)
(* Applying a landed pending write: a torn page reaches the platter with   *)
(* an invalid checksum.                                                    *)
(***************************************************************************)
Landed(w, o) == IF o = "clean" THEN w.page ELSE [w.page EXCEPT !.ok = FALSE]

(***************************************************************************)
(* A3: a crash.  Every pending write independently comes out clean, torn   *)
(* or dropped.  Clean and torn writes reach their address, dropped writes  *)
(* leave the old durable contents in place.  The queue is emptied and the  *)
(* root is unloaded.                                                       *)
(***************************************************************************)
A3 ==
    /\ \E f \in [V3 -> Outcomes] :
         V2' = [ l \in LBA |->
                   IF \E w \in V3 : w.lba = l /\ f[w] # "drop"
                   THEN LET hit == CHOOSE w \in V3 :
                                     w.lba = l /\ f[w] # "drop"
                        IN Landed(hit, f[hit])
                   ELSE V2[l] ]
    /\ V3' = {}
    /\ V5' = NONE
    /\ UNCHANGED <<V1, V4>>

(***************************************************************************)
(* A4: boot recovery from validated durable metadata.  The root named by a *)
(* checksum-valid meta page of maximal transaction id is loaded.           *)
(***************************************************************************)
A4 ==
    /\ V5 = NONE
    /\ SomeValidMeta
    /\ \E m \in MetaSlots :
         /\ IsValidMeta(m)
         /\ \A n \in MetaSlots : IsValidMeta(n) => V2[n].txn =< V2[m].txn
         /\ V5' = V2[m].root
    /\ UNCHANGED <<V1, V2, V3, V4>>

(***************************************************************************)
(* A5: boot recovery by scanning the leaves, applicable only when no meta  *)
(* page is valid.  The checksum-valid leaf of maximal transaction id is    *)
(* loaded.                                                                 *)
(***************************************************************************)
A5 ==
    /\ V5 = NONE
    /\ ~SomeValidMeta
    /\ \E l \in LBA :
         /\ IsValidLeaf(l)
         /\ \A o \in LBA : IsValidLeaf(o) => V2[o].txn =< V2[l].txn
         /\ V5' = l
    /\ UNCHANGED <<V1, V2, V3, V4>>

Next ==
    \/ \E k \in Key, d \in Data : A1(k, d)
    \/ A2
    \/ A3
    \/ A4
    \/ A5

(***************************************************************************)
(* No fairness condition is imposed.                                       *)
(***************************************************************************)
Spec == Init /\ [][Next]_vars

(***************************************************************************)
(* O1(k): the read interface.  A miss is reported when no root is loaded,  *)
(* when the root leaf fails its checksum (or is not there at all), or when *)
(* the key is absent from that leaf.                                       *)
(***************************************************************************)
O1(k) ==
    IF V5 = NONE THEN [kind |-> "miss"]
    ELSE IF ~IsValidLeaf(V5) THEN [kind |-> "miss"]
    ELSE IF V2[V5].entries[k] = NONE THEN [kind |-> "miss"]
    ELSE [kind |-> "hit", data |-> V2[V5].entries[k]]

(***************************************************************************)
(* O2: every reported hit returns a value that was committed for that key. *)
(***************************************************************************)
O2 == \A k \in Key : O1(k).kind = "hit" => O1(k).data \in V1[k]

(***************************************************************************)
(* O3: the next transaction number stays bounded.                          *)
(***************************************************************************)
O3 == V4 \in 1..(MaxTxn + 1)

=========================================================================
