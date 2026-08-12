---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* Crash-consistency metadata layer of a copy-on-write B+tree that uses    *)
(* leaf pages only.  Each update allocates a fresh leaf page and toggles   *)
(* one of the two meta (superblock) slots.  The device may persist the     *)
(* issued writes in any order; a crash may tear or drop any subset of the  *)
(* still-pending writes.  Checksums detect every torn page, so recovery    *)
(* either follows validated durable metadata or, lacking that, scans for   *)
(* the newest validated leaf.                                             *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Key,        \* finite set of keys
          Data,       \* finite set of values
          LBA,        \* finite set of device addresses
          MetaSlots,  \* two-element subset of LBA holding the meta pages
          MaxTxn,     \* bound on transaction identifiers
          NONE        \* absent sentinel

ASSUME /\ MetaSlots \subseteq LBA
       /\ Cardinality(MetaSlots) = 2
       /\ MaxTxn \in Nat
       /\ NONE \notin Data
       /\ NONE \notin LBA

VARIABLES
    V1,  \* [Key -> SUBSET Data]: every value committed for each key
    V2,  \* [LBA -> Page \cup {NONE}]: durable platter contents
    V3,  \* set of [lba, page]: issued, not yet durable writes
    V4,  \* next transaction number
    V5   \* recovered (loaded) leaf address, or NONE

vars == <<V1, V2, V3, V4, V5>>

-------------------------------------------------------------------------
(* Addresses that are not meta slots hold leaves. *)
LeafSlots == LBA \ MetaSlots

(* Total key-to-value-or-absent maps. *)
EntryMaps == [Key -> Data \cup {NONE}]
EmptyEntries == [k \in Key |-> NONE]

(* Exact page schemas.  "ok" is the checksum-valid flag. *)
MetaPage(t, r, b) == [kind |-> "meta", txn |-> t, root |-> r, ok |-> b]
LeafPage(t, e, b) == [kind |-> "leaf", txn |-> t, entries |-> e, ok |-> b]

MetaPages == [kind : {"meta"}, txn : 1..MaxTxn, root : LBA, ok : BOOLEAN]
LeafPages == [kind : {"leaf"}, txn : 1..MaxTxn, entries : EntryMaps,
              ok : BOOLEAN]
Pages == MetaPages \cup LeafPages

Writes == [lba : LBA, page : Pages]

(* Crash outcomes for a pending write. *)
Outcomes == {"clean", "torn", "drop"}

-------------------------------------------------------------------------
(* A durable page that passes its checksum. *)
IsValid(l) == V2[l] # NONE /\ V2[l].ok

(* Meta slots whose durable page is a checksum-valid meta page. *)
ValidMetas == {m \in MetaSlots : IsValid(m) /\ V2[m].kind = "meta"}

(* Leaf slots whose durable page is a checksum-valid leaf page. *)
ValidLeaves == {l \in LeafSlots : IsValid(l) /\ V2[l].kind = "leaf"}

(* Transaction score of a meta slot: the transaction identifier of its    *)
(* durable meta page when that page validates, and 0 otherwise, so that   *)
(* unwritten or corrupt slots are always overwritten first.               *)
MetaScore(m) == IF m \in ValidMetas THEN V2[m].txn ELSE 0

(* The leaf address of the loaded root, if it carries a usable leaf. *)
RootLoaded == /\ V5 # NONE
              /\ V2[V5] # NONE
              /\ V2[V5].ok
              /\ V2[V5].kind = "leaf"

(* Entries of the currently loaded root leaf; empty when nothing usable   *)
(* is loaded.                                                            *)
LoadedEntries == IF RootLoaded THEN V2[V5].entries ELSE EmptyEntries

(* A leaf address is free when nothing durable occupies it and no write   *)
(* to it is already in flight (copy-on-write never reuses live space).    *)
FreeLeaves == {l \in LeafSlots :
                  /\ V2[l] = NONE
                  /\ \A w \in V3 : w.lba # l}

-------------------------------------------------------------------------
TypeOK ==
    /\ V1 \in [Key -> SUBSET Data]
    /\ V2 \in [LBA -> Pages \cup {NONE}]
    /\ \A w \in V3 : w \in Writes
    /\ V4 \in 1..(MaxTxn + 1)
    /\ V5 \in LeafSlots \cup {NONE}

Init ==
    /\ V1 = [k \in Key |-> {}]
    /\ V2 = [l \in LBA |-> NONE]
    /\ V3 = {}
    /\ V4 = 1
    /\ V5 = NONE

-------------------------------------------------------------------------
(* A1(k, d): a successful cache fault.  Allocate an unused leaf, rewrite  *)
(* key k in the currently loaded entries, point the oldest durable meta   *)
(* slot at the new leaf, and queue both writes.  Nothing is durable yet.  *)
A1(k, d) ==
    /\ V4 <= MaxTxn
    /\ \E l \in FreeLeaves :
         \E m \in MetaSlots :
           /\ \A o \in MetaSlots : MetaScore(m) <= MetaScore(o)
           /\ V3' = V3 \cup
                      { [lba |-> l,
                         page |-> LeafPage(V4,
                                           [LoadedEntries EXCEPT ![k] = d],
                                           TRUE)],
                        [lba |-> m,
                         page |-> MetaPage(V4, l, TRUE)] }
    /\ V1' = [V1 EXCEPT ![k] = @ \cup {d}]
    /\ V4' = V4 + 1
    /\ UNCHANGED <<V2, V5>>

(* A2: the device makes one pending write durable. *)
A2 ==
    /\ \E w \in V3 :
         /\ V2' = [V2 EXCEPT ![w.lba] = w.page]
         /\ V3' = V3 \ {w}
    /\ UNCHANGED <<V1, V4, V5>>

(* Result of a pending write w that reaches the platter. *)
Landed(w, o) == IF o = "clean" THEN w.page ELSE [w.page EXCEPT !.ok = FALSE]

(* A3: a crash.  Every pending write independently completes cleanly, is  *)
(* torn (and so fails its checksum), or is dropped entirely, in which     *)
(* case the old durable contents survive.  The queue is emptied and the   *)
(* volatile root is lost.                                                 *)
A3 ==
    /\ \E outcome \in [V3 -> Outcomes] :
         V2' = [l \in LBA |->
                  LET reaching == {w \in V3 : w.lba = l /\ outcome[w] # "drop"}
                  IN  IF reaching = {}
                      THEN V2[l]
                      ELSE LET w == CHOOSE x \in reaching : TRUE
                           IN  Landed(w, outcome[w])]
    /\ V3' = {}
    /\ V5' = NONE
    /\ UNCHANGED <<V1, V4>>

(* A4: boot recovery from validated durable metadata: follow the root of  *)
(* a checksum-valid meta page with the greatest transaction identifier.   *)
A4 ==
    /\ V5 = NONE
    /\ ValidMetas # {}
    /\ \E m \in ValidMetas :
         /\ \A o \in ValidMetas : V2[o].txn <= V2[m].txn
         /\ V5' = V2[m].root
    /\ UNCHANGED <<V1, V2, V3, V4>>

(* A5: boot recovery with no usable metadata at all: scan the platter and *)
(* adopt the checksum-valid leaf with the greatest transaction id.        *)
A5 ==
    /\ V5 = NONE
    /\ ValidMetas = {}
    /\ ValidLeaves # {}
    /\ \E l \in ValidLeaves :
         /\ \A o \in ValidLeaves : V2[o].txn <= V2[l].txn
         /\ V5' = l
    /\ UNCHANGED <<V1, V2, V3, V4>>

Next ==
    \/ \E k \in Key, d \in Data : A1(k, d)
    \/ A2
    \/ A3
    \/ A4
    \/ A5

(* No fairness is imposed. *)
Spec == Init /\ [][Next]_vars

-------------------------------------------------------------------------
(* Reading key k through the loaded root. *)
O1(k) ==
    IF V5 = NONE
    THEN [kind |-> "miss"]
    ELSE IF V2[V5] = NONE \/ ~V2[V5].ok \/ V2[V5].kind # "leaf"
         THEN [kind |-> "miss"]
         ELSE IF V2[V5].entries[k] = NONE
              THEN [kind |-> "miss"]
              ELSE [kind |-> "hit", data |-> V2[V5].entries[k]]

(* Every reported hit returns a value that was committed for that key. *)
O2 == \A k \in Key : O1(k).kind = "hit" => O1(k).data \in V1[k]

(* The next transaction number stays within its bound. *)
O3 == V4 \in 1..(MaxTxn + 1)
=========================================================================
