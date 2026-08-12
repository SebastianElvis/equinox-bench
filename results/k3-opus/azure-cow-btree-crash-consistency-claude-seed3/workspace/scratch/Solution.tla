---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* Crash-consistency metadata layer of a copy-on-write B+tree that uses    *)
(* leaf pages only.                                                        *)
(*                                                                         *)
(*   V1 : per-key history of every successfully committed value            *)
(*   V2 : platter contents, one page (or NONE) per LBA                     *)
(*   V3 : issued but not-yet-durable page writes                           *)
(*   V4 : next transaction number                                          *)
(*   V5 : recovered (loaded) leaf address, or NONE                         *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Key, Data, LBA, MetaSlots, MaxTxn, NONE

ASSUME MetaSlots \subseteq LBA

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

----------------------------------------------------------------------------
(* Addresses that are not metadata slots hold leaf pages. *)
LeafSlots == LBA \ MetaSlots

TxnIds == 1..MaxTxn

(* A leaf holds the total map from keys to a value or the absent sentinel. *)
EntryMaps == [Key -> Data \cup {NONE}]

EmptyEntries == [k \in Key |-> NONE]

MetaPages == [kind : {"meta"}, txn : TxnIds, root : LeafSlots, ok : BOOLEAN]

LeafPages == [kind : {"leaf"}, txn : TxnIds, entries : EntryMaps, ok : BOOLEAN]

Pages == MetaPages \cup LeafPages

Writes == [lba : LBA, page : Pages]

(* Outcome of an in-flight write when the machine crashes. *)
Outcomes == {"clean", "torn", "drop"}

----------------------------------------------------------------------------
(* Durable page predicates. *)
HasPage(l) == V2[l] # NONE

IsMeta(l) == HasPage(l) /\ V2[l].kind = "meta"

IsLeaf(l) == HasPage(l) /\ V2[l].kind = "leaf"

(* Checksums detect every torn page, so ok is exactly validity. *)
ValidMeta(l) == IsMeta(l) /\ V2[l].ok

ValidLeaf(l) == IsLeaf(l) /\ V2[l].ok

(* A metadata slot scores its transaction id when it holds a valid meta    *)
(* page, and zero otherwise; the lowest score is the slot to overwrite.    *)
MetaScore(m) == IF ValidMeta(m) THEN V2[m].txn ELSE 0

(* The entries of the currently loaded root leaf. *)
LoadedEntries ==
    IF V5 # NONE /\ V5 \in LBA /\ IsLeaf(V5) /\ V2[V5].ok
        THEN V2[V5].entries
        ELSE EmptyEntries

TypeOK ==
    /\ V1 \in [Key -> SUBSET Data]
    /\ V2 \in [LBA -> Pages \cup {NONE}]
    /\ V3 \subseteq Writes
    /\ V4 \in 1..(MaxTxn + 1)
    /\ V5 \in LeafSlots \cup {NONE}

----------------------------------------------------------------------------
Init ==
    /\ V1 = [k \in Key |-> {}]
    /\ V2 = [l \in LBA |-> NONE]
    /\ V3 = {}
    /\ V4 = 1
    /\ V5 = NONE

----------------------------------------------------------------------------
(* A1(k, d): a successful cache fault.  A brand new leaf carrying the      *)
(* updated entry map and a toggled meta page pointing at it are queued as  *)
(* independent page writes.                                                *)
A1(k, d) ==
    /\ V4 \in TxnIds
    /\ \E l \in LeafSlots :
         /\ V2[l] = NONE
         /\ \A w \in V3 : w.lba # l
         /\ \E m \in MetaSlots :
              /\ \A m2 \in MetaSlots : MetaScore(m) <= MetaScore(m2)
              /\ LET leaf == [kind    |-> "leaf",
                              txn     |-> V4,
                              entries |-> [LoadedEntries EXCEPT ![k] = d],
                              ok      |-> TRUE]
                     meta == [kind |-> "meta",
                              txn  |-> V4,
                              root |-> l,
                              ok   |-> TRUE]
                 IN V3' = V3 \cup {[lba |-> l, page |-> leaf],
                                   [lba |-> m, page |-> meta]}
    /\ V1' = [V1 EXCEPT ![k] = @ \cup {d}]
    /\ V4' = V4 + 1
    /\ UNCHANGED <<V2, V5>>

(* A2: the device persists one pending write. *)
A2 ==
    /\ \E w \in V3 :
         /\ V2' = [V2 EXCEPT ![w.lba] = w.page]
         /\ V3' = V3 \ {w}
    /\ UNCHANGED <<V1, V4, V5>>

(* A3: crash.  Every pending write independently lands cleanly, lands torn *)
(* (checksum invalid), or is dropped, leaving the old durable contents.    *)
(* Where several writes race for one address the latest one wins.          *)
CrashPage(f, l) ==
    LET landing == {w \in V3 : w.lba = l /\ f[w] # "drop"}
    IN  IF landing = {}
            THEN V2[l]
            ELSE LET w == CHOOSE ww \in landing :
                              \A w2 \in landing : w2.page.txn <= ww.page.txn
                 IN IF f[w] = "clean"
                        THEN w.page
                        ELSE [w.page EXCEPT !.ok = FALSE]

A3 ==
    /\ \E f \in [V3 -> Outcomes] :
         V2' = [l \in LBA |-> CrashPage(f, l)]
    /\ V3' = {}
    /\ V5' = NONE
    /\ UNCHANGED <<V1, V4>>

(* A4: boot recovery from validated durable metadata. *)
A4 ==
    /\ V5 = NONE
    /\ \E m \in MetaSlots :
         /\ ValidMeta(m)
         /\ \A m2 \in MetaSlots : ValidMeta(m2) => V2[m2].txn <= V2[m].txn
         /\ V5' = V2[m].root
    /\ UNCHANGED <<V1, V2, V3, V4>>

(* A5: no meta page validates, so scan the platter for validated leaves. *)
A5 ==
    /\ V5 = NONE
    /\ \A m \in MetaSlots : ~ValidMeta(m)
    /\ \E l \in LeafSlots :
         /\ ValidLeaf(l)
         /\ \A l2 \in LeafSlots : ValidLeaf(l2) => V2[l2].txn <= V2[l].txn
         /\ V5' = l
    /\ UNCHANGED <<V1, V2, V3, V4>>

----------------------------------------------------------------------------
Next ==
    \/ \E k \in Key, d \in Data : A1(k, d)
    \/ A2
    \/ A3
    \/ A4
    \/ A5

(* No fairness condition is imposed. *)
Spec == Init /\ [][Next]_vars

----------------------------------------------------------------------------
(* O1(k): the client read. *)
O1(k) ==
    IF V5 = NONE
        THEN [kind |-> "miss"]
        ELSE IF ~ValidLeaf(V5)
            THEN [kind |-> "miss"]
            ELSE IF V2[V5].entries[k] = NONE
                THEN [kind |-> "miss"]
                ELSE [kind |-> "hit", data |-> V2[V5].entries[k]]

(* O2: every reported hit returns a value committed earlier for that key. *)
O2 == \A k \in Key : O1(k).kind = "hit" => O1(k).data \in V1[k]

(* O3: the next transaction number stays bounded. *)
O3 == V4 \in 1..(MaxTxn + 1)

============================================================================
