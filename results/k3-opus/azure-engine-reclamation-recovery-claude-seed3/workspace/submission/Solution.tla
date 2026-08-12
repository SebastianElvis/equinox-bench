------------------------------ MODULE Solution ------------------------------
(***************************************************************************)
(* Data-page allocation, reader pinning, deferred reclamation and          *)
(* post-crash allocator rebuild beneath a B+tree.                          *)
(*                                                                         *)
(*   V7 : committed root, a map from key to address or NONE                *)
(*   V1 : commit (transaction) counter                                     *)
(*   V8 : published reader records                                         *)
(*   V6 : registering (not yet published) reader records                   *)
(*   V5 : retired but still pinned addresses (pending frees)               *)
(*   V3 : addresses the allocator bitmap marks in use                      *)
(*   V2 : addresses the allocator bitmap marks free                        *)
(*   V9 : fresh addresses reserved by writes that failed before commit     *)
(*   V4 : TRUE exactly in the state immediately following recovery         *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Key,          \* finite set of keys
          LBA,          \* finite set of data-page addresses
          Reader,       \* finite set of reader identities
          MaxTxn,       \* bound on the commit counter
          MaxSnapshots, \* bound on the number of live readers
          NONE          \* "no address"

ASSUME NoneIsNotAnAddress == NONE \notin LBA
ASSUME BoundsAreNumbers   == MaxTxn \in Nat /\ MaxSnapshots \in Nat

VARIABLES V7, V1, V8, V6, V5, V3, V2, V9, V4

vars == <<V7, V1, V8, V6, V5, V3, V2, V9, V4>>

(***************************************************************************)
(* Reader records.                                                         *)
(***************************************************************************)
Snapshot == [id : Reader, txn : Nat, view : [Key -> LBA \cup {NONE}]]

(***************************************************************************)
(* O2 : the addresses reachable from the committed root.                   *)
(***************************************************************************)
O2 == {V7[k] : k \in Key} \ {NONE}

(***************************************************************************)
(* O9(r) : the addresses visible through the view captured by record r.    *)
(***************************************************************************)
O9(r) == {r.view[k] : k \in Key} \ {NONE}

(***************************************************************************)
(* O5 : every reader record that currently holds a pin, registering or     *)
(* published.                                                              *)
(***************************************************************************)
O5 == V6 \cup V8

(***************************************************************************)
(* O8(lba) : the pin count of an address, i.e. the number of reader        *)
(* records through whose captured view the address is visible.             *)
(***************************************************************************)
O8(lba) == Cardinality({r \in O5 : lba \in O9(r)})

(***************************************************************************)
(* O6 : the set of currently pinned addresses.                             *)
(***************************************************************************)
O6 == {l \in LBA : O8(l) > 0}

(***************************************************************************)
(* The reader identities that are in use.                                  *)
(***************************************************************************)
UsedIds == {r.id : r \in O5}

-----------------------------------------------------------------------------
(***************************************************************************)
(* Initial state: empty root, counter 1, no readers, nothing retired or    *)
(* reserved, every address free, and not in a post-recovery state.         *)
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

-----------------------------------------------------------------------------
(***************************************************************************)
(* A7(k) : allocate a free address, atomically publish it as the new       *)
(* mapping for k and increment the commit counter.  The replaced address   *)
(* is freed immediately only when its pin count is zero; otherwise it is   *)
(* retired into the pending-free set and stays marked in use.              *)
(***************************************************************************)
A7(k) ==
  /\ V1 < MaxTxn
  /\ \E l \in V2 :
       LET old      == V7[k]
           reclaim  == old # NONE /\ O8(old) = 0
           retire   == old # NONE /\ O8(old) > 0
       IN  /\ V7' = [V7 EXCEPT ![k] = l]
           /\ V1' = V1 + 1
           /\ V3' = IF reclaim THEN (V3 \cup {l}) \ {old} ELSE V3 \cup {l}
           /\ V2' = IF reclaim THEN (V2 \ {l}) \cup {old} ELSE V2 \ {l}
           /\ V5' = IF retire  THEN V5 \cup {old} ELSE V5
  /\ UNCHANGED <<V8, V6, V9>>
  /\ V4' = FALSE

(***************************************************************************)
(* A2 : drain the pending-free set, releasing every retired address whose  *)
(* current pin count is zero.                                              *)
(***************************************************************************)
A2 ==
  /\ LET drainable == {l \in V5 : O8(l) = 0}
     IN  /\ drainable # {}
         /\ V5' = V5 \ drainable
         /\ V3' = V3 \ drainable
         /\ V2' = V2 \cup drainable
  /\ UNCHANGED <<V7, V1, V8, V6, V9>>
  /\ V4' = FALSE

(***************************************************************************)
(* A8 : a write reserves a fresh address but fails before commit, so the   *)
(* address is marked in use without ever becoming reachable from the root. *)
(***************************************************************************)
A8 ==
  /\ \E l \in V2 :
       /\ V9' = V9 \cup {l}
       /\ V3' = V3 \cup {l}
       /\ V2' = V2 \ {l}
  /\ UNCHANGED <<V7, V1, V8, V6, V5>>
  /\ V4' = FALSE

(***************************************************************************)
(* A9 : the failed write returns one of its reservations to the allocator. *)
(***************************************************************************)
A9 ==
  /\ \E l \in V9 :
       /\ V9' = V9 \ {l}
       /\ V3' = V3 \ {l}
       /\ V2' = V2 \cup {l}
  /\ UNCHANGED <<V7, V1, V8, V6, V5>>
  /\ V4' = FALSE

(***************************************************************************)
(* A4(k) : remove an unpinned mapped address from the root, free it and    *)
(* increment the commit counter.                                           *)
(***************************************************************************)
A4(k) ==
  /\ V1 < MaxTxn
  /\ V7[k] # NONE
  /\ O8(V7[k]) = 0
  /\ V7' = [V7 EXCEPT ![k] = NONE]
  /\ V1' = V1 + 1
  /\ V3' = V3 \ {V7[k]}
  /\ V2' = V2 \cup {V7[k]}
  /\ V5' = V5 \ {V7[k]}
  /\ UNCHANGED <<V8, V6, V9>>
  /\ V4' = FALSE

(***************************************************************************)
(* A1 : a reader takes an unused identity, captures the current root and   *)
(* transaction, and thereby establishes its pin before publication.        *)
(***************************************************************************)
A1 ==
  /\ Cardinality(O5) < MaxSnapshots
  /\ \E r \in Reader \ UsedIds :
       V6' = V6 \cup {[id |-> r, txn |-> V1, view |-> V7]}
  /\ UNCHANGED <<V7, V1, V8, V5, V3, V2, V9>>
  /\ V4' = FALSE

(***************************************************************************)
(* A5 : publish one registering reader record.                             *)
(***************************************************************************)
A5 ==
  /\ \E r \in V6 :
       /\ V6' = V6 \ {r}
       /\ V8' = V8 \cup {r}
  /\ UNCHANGED <<V7, V1, V5, V3, V2, V9>>
  /\ V4' = FALSE

(***************************************************************************)
(* A3 : a published reader leaves; pending frees are not drained here.     *)
(***************************************************************************)
A3 ==
  /\ \E r \in V8 : V8' = V8 \ {r}
  /\ UNCHANGED <<V7, V1, V6, V5, V3, V2, V9>>
  /\ V4' = FALSE

(***************************************************************************)
(* A6 : crash and recovery.  All volatile reader state, pending frees and  *)
(* failed-write reservations are lost; the committed root survives and the *)
(* allocator bitmap is rebuilt so that exactly the addresses reachable     *)
(* from the root are in use and every other address is free.               *)
(***************************************************************************)
A6 ==
  /\ V3' = O2
  /\ V2' = LBA \ O2
  /\ V8' = {}
  /\ V6' = {}
  /\ V5' = {}
  /\ V9' = {}
  /\ UNCHANGED <<V7, V1>>
  /\ V4' = TRUE

-----------------------------------------------------------------------------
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

(***************************************************************************)
(* No fairness condition is imposed.                                       *)
(***************************************************************************)
Spec == Init /\ [][Next]_vars

-----------------------------------------------------------------------------
(***************************************************************************)
(* O11 : type correctness.                                                 *)
(***************************************************************************)
O11 ==
  /\ V7 \in [Key -> LBA \cup {NONE}]
  /\ V1 \in Nat /\ V1 >= 1
  /\ V8 \subseteq Snapshot
  /\ V6 \subseteq Snapshot
  /\ V5 \subseteq LBA
  /\ V3 \subseteq LBA
  /\ V2 \subseteq LBA
  /\ V9 \subseteq LBA
  /\ V4 \in BOOLEAN

(***************************************************************************)
(* O7 : every address visible to a registering or published reader is      *)
(* protected -- it is marked in use and never handed back to the           *)
(* allocator while the pin lasts.                                          *)
(***************************************************************************)
O7 == \A r \in O5 : \A l \in O9(r) : l \in V3 /\ l \notin V2

(***************************************************************************)
(* O4 : the allocator bitmap is a disjoint partition of LBA.               *)
(***************************************************************************)
O4 == V3 \cap V2 = {} /\ V3 \cup V2 = LBA

(***************************************************************************)
(* O3 : every address of the current root is in use and is not pending     *)
(* reclamation.                                                            *)
(***************************************************************************)
O3 == O2 \subseteq V3 /\ O2 \cap V5 = {}

(***************************************************************************)
(* O10 : the state immediately after recovery has exactly the rebuilt      *)
(* bitmap and no volatile state at all.                                    *)
(***************************************************************************)
O10 ==
  V4 => /\ V3 = O2
        /\ V2 = LBA \ O2
        /\ V5 = {}
        /\ V9 = {}
        /\ V6 = {}
        /\ V8 = {}

(***************************************************************************)
(* O1 : publication ordering.  Reader identities are distinct, no record   *)
(* is registering and published at once, and a record can only have        *)
(* captured a transaction that had already committed.                      *)
(***************************************************************************)
O1 ==
  /\ Cardinality(UsedIds) = Cardinality(O5)
  /\ {r.id : r \in V6} \cap {r.id : r \in V8} = {}
  /\ \A r \in O5 : r.txn <= V1 /\ r.txn >= 1

(***************************************************************************)
(* O14 : failed-write reservations are marked in use but are disjoint from *)
(* committed state and from pending frees.                                 *)
(***************************************************************************)
O14 ==
  /\ V9 \subseteq V3
  /\ V9 \cap O2 = {}
  /\ V9 \cap V5 = {}

(***************************************************************************)
(* O12 : the number of live readers respects MaxSnapshots.                 *)
(***************************************************************************)
O12 == Cardinality(O5) <= MaxSnapshots /\ UsedIds \subseteq Reader

(***************************************************************************)
(* O13 : retired addresses stay allocated, are unreachable from the root,  *)
(* and are never reserved; a drained address is one nobody pins.           *)
(***************************************************************************)
O13 == V5 \subseteq V3 /\ V5 \cap O2 = {} /\ V5 \cap V2 = {}

=============================================================================
