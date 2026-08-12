-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Data-page allocation, reader pinning, deferred reclamation and          *)
(* post-crash allocator rebuild beneath a B+tree.                          *)
(*                                                                         *)
(*   V7  root: each key maps to a data address or NONE (committed state)   *)
(*   V1  commit counter (the transaction identifier handed to readers)     *)
(*   V8  published reader records                                          *)
(*   V6  registering (not yet published) reader records                    *)
(*   V5  retired but still pinned addresses (pending frees)                *)
(*   V3  allocator: addresses in use                                       *)
(*   V2  allocator: free addresses                                         *)
(*   V9  fresh addresses reserved by writes that failed before commit      *)
(*   V4  TRUE exactly in the state immediately following recovery          *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Key, LBA, Reader, MaxTxn, MaxSnapshots, NONE

VARIABLES V7, V1, V8, V6, V5, V3, V2, V9, V4

vars == <<V7, V1, V8, V6, V5, V3, V2, V9, V4>>

(***************************************************************************)
(* Auxiliary definitions                                                   *)
(***************************************************************************)

Address == LBA \cup {NONE}

RootView == [Key -> Address]

\* Reader records: identity, captured transaction, captured root view.
Record == [reader : Reader, txn : 1..MaxTxn, view : RootView]

\* The addresses reachable through a root view.
Pages(rt) == {rt[k] : k \in Key} \ {NONE}

\* Every reader that currently holds a pin: registering ones pin their pages
\* before publication, published ones keep pinning them until they leave.
Live == V6 \cup V8

(***************************************************************************)
(* O8(lba) is the pin count of an address: the number of live readers that *)
(* can still see it through their captured root view.  O9(r) is the set of *)
(* addresses pinned by the reader identity r.                              *)
(***************************************************************************)
O8(lba) == Cardinality({s \in Live : \E k \in Key : s.view[k] = lba})

O9(r) == UNION {Pages(s.view) : s \in {t \in Live : t.reader = r}}

Pinned(lba) == O8(lba) > 0

(***************************************************************************)
(* Initial state: empty root, counter at 1, no readers, nothing pending,   *)
(* every address free, not in a post-recovery state.                       *)
(***************************************************************************)
Init ==
    /\ V7 = [k \in Key |-> NONE]
    /\ V1 = 1
    /\ V8 = {}
    /\ V6 = {}
    /\ V5 = {}
    /\ V3 = {}
    /\ V2 = LBA
    /\ V9 = {}
    /\ V4 = FALSE

(***************************************************************************)
(* A7(k): allocate a fresh address, atomically publish it as the new       *)
(* mapping of k and bump the commit counter.  The replaced address is      *)
(* freed immediately only when nothing pins it; otherwise it is retired    *)
(* into the pending-free set.                                              *)
(***************************************************************************)
A7(k) ==
    /\ V1 < MaxTxn
    /\ \E l \in V2 :
         LET old     == V7[k]
             retire  == (old # NONE) /\ Pinned(old)
             release == (old # NONE) /\ ~Pinned(old)
         IN /\ V7' = [V7 EXCEPT ![k] = l]
            /\ V1' = V1 + 1
            /\ V3' = IF release THEN (V3 \cup {l}) \ {old} ELSE V3 \cup {l}
            /\ V2' = IF release THEN (V2 \ {l}) \cup {old} ELSE V2 \ {l}
            /\ V5' = IF retire THEN V5 \cup {old} ELSE V5
    /\ UNCHANGED <<V8, V6, V9>>
    /\ V4' = FALSE

(***************************************************************************)
(* A2: deferred reclamation.  Every pending address whose pin count has    *)
(* dropped to zero is returned to the allocator.                           *)
(***************************************************************************)
A2 ==
    LET drain == {l \in V5 : ~Pinned(l)}
    IN /\ drain # {}
       /\ V5' = V5 \ drain
       /\ V3' = V3 \ drain
       /\ V2' = V2 \cup drain
       /\ UNCHANGED <<V7, V1, V8, V6, V9>>
       /\ V4' = FALSE

(***************************************************************************)
(* A8 / A9: a write that fails before commit reserves a fresh address      *)
(* without touching the root, and may later return it.                     *)
(***************************************************************************)
A8 ==
    /\ \E l \in V2 :
         /\ V9' = V9 \cup {l}
         /\ V3' = V3 \cup {l}
         /\ V2' = V2 \ {l}
    /\ UNCHANGED <<V7, V1, V8, V6, V5>>
    /\ V4' = FALSE

A9 ==
    /\ \E l \in V9 :
         /\ V9' = V9 \ {l}
         /\ V3' = V3 \ {l}
         /\ V2' = V2 \cup {l}
    /\ UNCHANGED <<V7, V1, V8, V6, V5>>
    /\ V4' = FALSE

(***************************************************************************)
(* A4(k): commit the removal of an unpinned mapping and free its address.  *)
(***************************************************************************)
A4(k) ==
    /\ V1 < MaxTxn
    /\ V7[k] # NONE
    /\ ~Pinned(V7[k])
    /\ V7' = [V7 EXCEPT ![k] = NONE]
    /\ V1' = V1 + 1
    /\ V3' = V3 \ {V7[k]}
    /\ V2' = V2 \cup {V7[k]}
    /\ UNCHANGED <<V8, V6, V5, V9>>
    /\ V4' = FALSE

(***************************************************************************)
(* A1: a reader takes an unused identity, captures the current root and    *)
(* transaction, and establishes its pin (membership of V6 already pins     *)
(* every address of the captured view) before it becomes visible.          *)
(***************************************************************************)
A1 ==
    /\ Cardinality(Live) < MaxSnapshots
    /\ \E r \in Reader :
         /\ \A s \in Live : s.reader # r
         /\ V6' = V6 \cup {[reader |-> r, txn |-> V1, view |-> V7]}
    /\ UNCHANGED <<V7, V1, V8, V5, V3, V2, V9>>
    /\ V4' = FALSE

(***************************************************************************)
(* A5: publish one registering reader record.                              *)
(***************************************************************************)
A5 ==
    /\ \E s \in V6 :
         /\ V6' = V6 \ {s}
         /\ V8' = V8 \cup {s}
    /\ UNCHANGED <<V7, V1, V5, V3, V2, V9>>
    /\ V4' = FALSE

(***************************************************************************)
(* A3: a published reader goes away; pending frees are not drained here.   *)
(***************************************************************************)
A3 ==
    /\ \E s \in V8 : V8' = V8 \ {s}
    /\ UNCHANGED <<V7, V1, V6, V5, V3, V2, V9>>
    /\ V4' = FALSE

(***************************************************************************)
(* A6: crash and recovery.  All volatile reader state, pending frees and   *)
(* failed-write reservations are lost; the ephemeral allocator bitmap is   *)
(* rebuilt so that exactly the addresses reachable from the committed root *)
(* are in use.  The committed root and the commit counter survive.         *)
(***************************************************************************)
A6 ==
    /\ V3' = Pages(V7)
    /\ V2' = LBA \ Pages(V7)
    /\ V5' = {}
    /\ V6' = {}
    /\ V8' = {}
    /\ V9' = {}
    /\ V4' = TRUE
    /\ UNCHANGED <<V7, V1>>

Next ==
    \/ \E k \in Key : A7(k)
    \/ \E k \in Key : A4(k)
    \/ A2
    \/ A8
    \/ A9
    \/ A1
    \/ A5
    \/ A3
    \/ A6

\* No fairness condition is imposed.
Spec == Init /\ [][Next]_vars

(***************************************************************************)
(* Properties                                                              *)
(***************************************************************************)

\* O11: type correctness, including the commit and reader bounds.
O11 ==
    /\ V7 \in RootView
    /\ V1 \in 1..MaxTxn
    /\ V8 \subseteq Record
    /\ V6 \subseteq Record
    /\ V5 \subseteq LBA
    /\ V3 \subseteq LBA
    /\ V2 \subseteq LBA
    /\ V9 \subseteq LBA
    /\ V4 \in BOOLEAN
    /\ Cardinality(Live) <= MaxSnapshots

\* O1: publication ordering.  A reader is in at most one phase, a captured
\* transaction never runs ahead of the commit counter, and a record can only
\* be published once its pin protects every address of its captured view.
O1 ==
    /\ \A s \in V6 : \A t \in V8 : s.reader # t.reader
    /\ \A s \in Live : s.txn <= V1
    /\ \A s \in V8 : \A k \in Key :
         s.view[k] # NONE => (s.view[k] \in V3 /\ s.view[k] \notin V2)

\* O2: allocator accounting.  An address is in use exactly when it is part of
\* the committed root, retired but still pinned, or held by a failed write.
O2 == V3 = (Pages(V7) \cup V5 \cup V9)

\* O3: every current root address is in use and not awaiting reclamation.
O3 ==
    \A k \in Key :
        V7[k] # NONE => (V7[k] \in V3 /\ V7[k] \notin V5 /\ V7[k] \notin V2)

\* O4: the allocator bitmap is a disjoint partition of the addresses.
O4 ==
    /\ V3 \cap V2 = {}
    /\ V3 \cup V2 = LBA
    /\ V3 \subseteq LBA
    /\ V2 \subseteq LBA

\* O5: a free address is referenced by nobody.
O5 ==
    \A l \in V2 :
        /\ l \notin Pages(V7)
        /\ l \notin V5
        /\ l \notin V9
        /\ O8(l) = 0

\* O6: distinct keys never share a data address.
O6 ==
    \A k1 \in Key : \A k2 \in Key :
        (k1 # k2 /\ V7[k1] # NONE) => V7[k1] # V7[k2]

\* O7: no use after free.  Every address visible to a registering or a
\* published reader stays allocated.
O7 ==
    \A s \in Live : \A k \in Key :
        s.view[k] # NONE => (s.view[k] \in V3 /\ s.view[k] \notin V2)

\* O10: the rebuilt bitmap.  Immediately after recovery the addresses in use
\* are exactly those reachable from the committed root, everything else is
\* free, and no volatile state survived.
O10 ==
    V4 =>
        /\ V3 = Pages(V7)
        /\ V2 = LBA \ Pages(V7)
        /\ V5 = {}
        /\ V6 = {}
        /\ V8 = {}
        /\ V9 = {}

\* O12: reader identities are unique among live records.
O12 == Cardinality({s.reader : s \in Live}) = Cardinality(Live)

\* O13: retired addresses stay allocated, are no longer part of the root, and
\* are pending only while something can still see them or nothing drained yet.
O13 ==
    /\ V5 \subseteq V3
    /\ V5 \cap V2 = {}
    /\ V5 \cap Pages(V7) = {}

\* O14: addresses reserved by a failed write are separate from committed and
\* pending state.
O14 ==
    /\ V9 \subseteq V3
    /\ V9 \cap V2 = {}
    /\ V9 \cap V5 = {}
    /\ V9 \cap Pages(V7) = {}

=================================================================================
