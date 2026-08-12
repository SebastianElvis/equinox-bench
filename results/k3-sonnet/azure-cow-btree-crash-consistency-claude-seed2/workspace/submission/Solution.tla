---------------------------- MODULE Solution ----------------------------
(* Crash-consistency metadata layer of a copy-on-write B+tree that only
   ever has leaf pages.  Two of the LBAs (MetaSlots) hold alternating
   "meta" (superblock) pages that each name a durable root leaf; every
   other LBA can hold an immutable "leaf" page written once and never
   again overwritten (append-only / copy-on-write). *)

EXTENDS Naturals, FiniteSets

CONSTANTS
    Key, Data, LBA, MetaSlots, MaxTxn, NONE

ASSUME MetaSlots \subseteq LBA
ASSUME NONE \notin LBA /\ NONE \notin Data

LeafAddrs == LBA \ MetaSlots

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

-----------------------------------------------------------------------------
(* Page shapes *)

Entries == [Key -> Data \cup {NONE}]

MetaPage(t, r, b) == [kind |-> "meta", txn |-> t, root |-> r, ok |-> b]
LeafPage(t, e, b) == [kind |-> "leaf", txn |-> t, entries |-> e, ok |-> b]

IsValidMeta(a) == V2[a] # NONE /\ V2[a].kind = "meta" /\ V2[a].ok
IsValidLeaf(a) == V2[a] # NONE /\ V2[a].kind = "leaf" /\ V2[a].ok

(* entries visible to a new write: those of the currently loaded root,
   or an all-absent map when no root is loaded, or when the loaded root
   turns out not to be a durable, checksum-valid leaf (a device may make
   a meta write durable before the leaf write it references) *)
CurrentEntries ==
    IF V5 = NONE \/ ~IsValidLeaf(V5) THEN [kk \in Key |-> NONE] ELSE V2[V5].entries

(* score used to pick which meta slot to overwrite: an invalid/unwritten
   slot always scores lower (0) than any slot holding a valid meta page,
   whose score is its transaction id (>= 1) *)
MetaScore(a) == IF IsValidMeta(a) THEN V2[a].txn ELSE 0

Pending(a) == \E w \in V3 : w.lba = a

-----------------------------------------------------------------------------
(* Type invariant (auxiliary, not part of the required interface) *)

PageType ==
    [kind: {"meta"}, txn: 1..MaxTxn, root: LeafAddrs, ok: BOOLEAN]
    \cup
    [kind: {"leaf"}, txn: 1..MaxTxn, entries: Entries, ok: BOOLEAN]

TypeOK ==
    /\ V1 \in [Key -> SUBSET Data]
    /\ V2 \in [LBA -> PageType \cup {NONE}]
    /\ V3 \subseteq [lba: LBA, page: PageType]
    /\ V4 \in 1..(MaxTxn + 1)
    /\ V5 \in LeafAddrs \cup {NONE}

-----------------------------------------------------------------------------
(* Initial state *)

Init ==
    /\ V1 = [k \in Key |-> {}]
    /\ V2 = [a \in LBA |-> NONE]
    /\ V3 = {}
    /\ V4 = 1
    /\ V5 = NONE

-----------------------------------------------------------------------------
(* Transitions *)

A1(k, d) ==
    /\ V4 <= MaxTxn
    /\ \E la \in LeafAddrs :
        /\ V2[la] = NONE
        /\ ~Pending(la)
        /\ \E s \in MetaSlots :
            /\ ~Pending(s)
            /\ \A s2 \in MetaSlots : MetaScore(s) <= MetaScore(s2)
            /\ LET newEntries == [CurrentEntries EXCEPT ![k] = d]
                   newLeaf == LeafPage(V4, newEntries, TRUE)
                   newMeta == MetaPage(V4, la, TRUE)
               IN  V3' = V3 \cup { [lba |-> la, page |-> newLeaf],
                                    [lba |-> s,  page |-> newMeta] }
    /\ V1' = [V1 EXCEPT ![k] = @ \cup {d}]
    /\ V4' = V4 + 1
    /\ UNCHANGED <<V2, V5>>

A2 ==
    /\ \E w \in V3 :
        /\ V2' = [V2 EXCEPT ![w.lba] = w.page]
        /\ V3' = V3 \ {w}
    /\ UNCHANGED <<V1, V4, V5>>

A3 ==
    /\ \E outcome \in [V3 -> {"clean", "torn", "drop"}] :
        V2' = [a \in LBA |->
                IF Pending(a)
                THEN LET w == CHOOSE w2 \in V3 : w2.lba = a
                     IN  IF outcome[w] = "clean" THEN w.page
                         ELSE IF outcome[w] = "torn" THEN [w.page EXCEPT !.ok = FALSE]
                         ELSE V2[a]
                ELSE V2[a]]
    /\ V3' = {}
    /\ V5' = NONE
    /\ UNCHANGED <<V1, V4>>

A4 ==
    /\ V5 = NONE
    /\ \E a \in MetaSlots :
        /\ IsValidMeta(a)
        /\ \A b \in MetaSlots : IsValidMeta(b) => V2[b].txn <= V2[a].txn
        /\ V5' = V2[a].root
    /\ UNCHANGED <<V1, V2, V3, V4>>

A5 ==
    /\ V5 = NONE
    /\ \A a \in MetaSlots : ~IsValidMeta(a)
    /\ \E a \in LeafAddrs :
        /\ IsValidLeaf(a)
        /\ \A b \in LeafAddrs : IsValidLeaf(b) => V2[b].txn <= V2[a].txn
        /\ V5' = a
    /\ UNCHANGED <<V1, V2, V3, V4>>

Next ==
    \/ \E k \in Key, d \in Data : A1(k, d)
    \/ A2
    \/ A3
    \/ A4
    \/ A5

Spec == Init /\ [][Next]_vars

-----------------------------------------------------------------------------
(* Observations and properties *)

O1(k) ==
    IF \/ V5 = NONE
       \/ ~IsValidLeaf(V5)
       \/ V2[V5].entries[k] = NONE
    THEN [kind |-> "miss"]
    ELSE [kind |-> "hit", data |-> V2[V5].entries[k]]

O2 == \A k \in Key : O1(k).kind = "hit" => O1(k).data \in V1[k]

O3 == V4 <= MaxTxn + 1

=============================================================================
