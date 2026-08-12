-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Data-page allocation, reader pinning, deferred reclamation and          *)
(* post-crash allocator rebuild beneath a B+tree.                          *)
(*                                                                         *)
(*   V7 : committed root, a map from Key to an address or NONE             *)
(*   V1 : commit (transaction) counter                                     *)
(*   V8 : published reader records                                         *)
(*   V6 : registering (not yet published) reader records                   *)
(*   V5 : retired but still pinned addresses (pending frees)               *)
(*   V3 : allocator bitmap, addresses marked in use                        *)
(*   V2 : allocator bitmap, addresses marked free                          *)
(*   V9 : fresh addresses reserved by writes that failed before commit     *)
(*   V4 : TRUE exactly in a state immediately following recovery           *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Key,          \* finite set of keys
          LBA,          \* finite set of data-page addresses
          Reader,       \* finite set of reader identities
          MaxTxn,       \* bound on the commit counter
          MaxSnapshots, \* bound on the number of live readers
          NONE          \* "no address"

VARIABLES V7, V1, V8, V6, V5, V3, V2, V9, V4

vars == <<V7, V1, V8, V6, V5, V3, V2, V9, V4>>

--------------------------------------------------------------------------------
(* Static structure *)

Address == LBA \cup {NONE}

RootView == [Key -> Address]

(* A reader record: identity, captured transaction, captured root view. *)
Record == [rd : Reader, txn : Nat, view : RootView]

(* The addresses reachable through a root view. *)
Addrs(f) == {f[k] : k \in Key} \ {NONE}

(* Addresses reachable from the committed root. *)
RootAddrs == Addrs(V7)

(* All reader records, registering or published. *)
Live == V6 \cup V8

(* Reader identities currently in use. *)
LiveIds == {s.rd : s \in Live}

--------------------------------------------------------------------------------
(* Derived observers *)

(* O8(lba): the pin count of an address -- the number of live reader        *)
(* records (registering or published) whose captured view exposes it.       *)
O8(lba) == Cardinality({s \in Live : lba \in Addrs(s.view)})

(* O9(r): the set of addresses pinned by reader identity r. *)
O9(r) == UNION {Addrs(s.view) : s \in {t \in Live : t.rd = r}}

(* Pending frees that no live reader pins any more. *)
Drainable == {l \in V5 : O8(l) = 0}

--------------------------------------------------------------------------------
(* Initial predicate *)

Init ==
  /\ V7 = [k \in Key |-> NONE]   \* empty root
  /\ V1 = 1                      \* commit counter starts at one
  /\ V8 = {}                     \* no published readers
  /\ V6 = {}                     \* no registering readers
  /\ V5 = {}                     \* nothing retired
  /\ V3 = {}                     \* nothing in use
  /\ V2 = LBA                    \* every address free
  /\ V9 = {}                     \* no failed-write reservations
  /\ V4 = FALSE                  \* not a post-recovery state

--------------------------------------------------------------------------------
(* Transitions *)

(* A7(k): a successful write.  Allocate a fresh address, atomically publish *)
(* it as the new mapping of k and bump the commit counter.  The replaced    *)
(* address is freed at once when nothing pins it, otherwise it is retired   *)
(* into the pending-free set and stays marked in use.                       *)
A7(k) ==
  /\ V1 < MaxTxn
  /\ \E new \in V2 :
       LET old == V7[k] IN
       /\ V7' = [V7 EXCEPT ![k] = new]
       /\ V1' = V1 + 1
       /\ IF old = NONE
            THEN /\ V3' = V3 \cup {new}
                 /\ V2' = V2 \ {new}
                 /\ V5' = V5
            ELSE IF O8(old) = 0
                   THEN /\ V3' = (V3 \cup {new}) \ {old}
                        /\ V2' = (V2 \ {new}) \cup {old}
                        /\ V5' = V5
                   ELSE /\ V3' = V3 \cup {new}
                        /\ V2' = V2 \ {new}
                        /\ V5' = V5 \cup {old}
  /\ V4' = FALSE
  /\ UNCHANGED <<V8, V6, V9>>

(* A2: deferred reclamation.  Every pending address whose pin count has     *)
(* dropped to zero is returned to the allocator.                            *)
A2 ==
  /\ Drainable # {}
  /\ V5' = V5 \ Drainable
  /\ V3' = V3 \ Drainable
  /\ V2' = V2 \cup Drainable
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V8, V6, V9>>

(* A8: a write reserves a fresh address but fails before committing, so the *)
(* root is untouched and the address is held in the failed-write set.       *)
A8 ==
  /\ \E new \in V2 :
       /\ V9' = V9 \cup {new}
       /\ V3' = V3 \cup {new}
       /\ V2' = V2 \ {new}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V8, V6, V5>>

(* A9: the failed write returns one of its reservations to the allocator. *)
A9 ==
  /\ \E l \in V9 :
       /\ V9' = V9 \ {l}
       /\ V3' = V3 \ {l}
       /\ V2' = V2 \cup {l}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V8, V6, V5>>

(* A4(k): delete.  An unpinned mapped address is dropped from the root and  *)
(* freed immediately; the commit counter advances.                          *)
A4(k) ==
  /\ V1 < MaxTxn
  /\ V7[k] # NONE
  /\ O8(V7[k]) = 0
  /\ V3' = V3 \ {V7[k]}
  /\ V2' = V2 \cup {V7[k]}
  /\ V7' = [V7 EXCEPT ![k] = NONE]
  /\ V1' = V1 + 1
  /\ V4' = FALSE
  /\ UNCHANGED <<V8, V6, V5, V9>>

(* A1: a reader takes an unused identity, captures the current root and     *)
(* commit counter, and pins everything visible through that view.  The pin  *)
(* is established (the record joins V6) before publication.                 *)
A1 ==
  /\ Cardinality(Live) < MaxSnapshots
  /\ \E r \in Reader \ LiveIds :
       V6' = V6 \cup {[rd |-> r, txn |-> V1, view |-> V7]}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V8, V5, V3, V2, V9>>

(* A5: publication of one registering reader record. *)
A5 ==
  /\ \E s \in V6 :
       /\ V6' = V6 \ {s}
       /\ V8' = V8 \cup {s}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V5, V3, V2, V9>>

(* A3: a published reader goes away.  Pending frees are not drained here;   *)
(* reclamation happens later, in A2.                                        *)
A3 ==
  /\ \E s \in V8 : V8' = V8 \ {s}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V6, V5, V3, V2, V9>>

(* A6: crash and recovery.  All volatile state -- readers, pending frees    *)
(* and failed-write reservations -- is lost, and the ephemeral allocator    *)
(* bitmap is rebuilt: exactly the addresses reachable from the committed    *)
(* root are in use, every other address is free.                            *)
A6 ==
  /\ V8' = {}
  /\ V6' = {}
  /\ V5' = {}
  /\ V9' = {}
  /\ V3' = RootAddrs
  /\ V2' = LBA \ RootAddrs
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

(* No fairness condition is imposed. *)
Spec == Init /\ [][Next]_vars

--------------------------------------------------------------------------------
(* Properties *)

(* O13: type correctness. *)
O13 ==
  /\ V7 \in RootView
  /\ V1 \in Nat /\ V1 >= 1
  /\ V8 \subseteq Record
  /\ V6 \subseteq Record
  /\ V5 \subseteq LBA
  /\ V3 \subseteq LBA
  /\ V2 \subseteq LBA
  /\ V9 \subseteq LBA
  /\ V4 \in BOOLEAN

(* O1: publication ordering.  A record reaches V8 only by leaving V6, so no *)
(* identity is registering and published at once, and a captured           *)
(* transaction never runs ahead of the commit counter.                      *)
O1 ==
  /\ \A s \in Live : s.txn <= V1
  /\ \A s \in V6 : \A t \in V8 : s.rd # t.rd
  /\ V6 \cap V8 = {}

(* O2: the declared bounds are respected. *)
O2 ==
  /\ V1 <= MaxTxn
  /\ Cardinality(Live) <= MaxSnapshots

(* O3: every address of the current root is marked in use and is not        *)
(* awaiting reclamation.                                                    *)
O3 ==
  \A k \in Key : V7[k] # NONE => /\ V7[k] \in V3
                                 /\ V7[k] \notin V5

(* O4: the allocator bitmap is a partition of the address space. *)
O4 ==
  /\ V3 \cap V2 = {}
  /\ V3 \cup V2 = LBA

(* O5: retired addresses stay allocated, are never free, and are no longer  *)
(* reachable from the committed root.                                       *)
O5 ==
  /\ V5 \subseteq V3
  /\ V5 \cap V2 = {}
  /\ V5 \cap RootAddrs = {}

(* O6: reader identities are unique among live records. *)
O6 == Cardinality(LiveIds) = Cardinality(Live)

(* O7: no use after free.  Every address visible to a registering or        *)
(* published reader is pinned, hence still in use and never recycled.       *)
O7 ==
  \A s \in Live : \A k \in Key :
     s.view[k] # NONE => /\ s.view[k] \in V3
                         /\ s.view[k] \notin V2
                         /\ s.view[k] \notin V9

(* O10: the rebuilt bitmap is exactly the reachable set, and no volatile    *)
(* state survives recovery.                                                 *)
O10 ==
  V4 => /\ V3 = RootAddrs
        /\ V2 = LBA \ RootAddrs
        /\ V5 = {}
        /\ V6 = {}
        /\ V8 = {}
        /\ V9 = {}

(* O11: allocator accounting.  Every address in use is justified by the     *)
(* root, by a pending free, or by a failed-write reservation.               *)
O11 == V3 = RootAddrs \cup V5 \cup V9

(* O12: a pinned address is either still current or retired-but-pending. *)
O12 ==
  \A s \in Live : Addrs(s.view) \subseteq (RootAddrs \cup V5)

(* O14: failed-write reservations are disjoint from committed and pending   *)
(* state, and are marked in use while held.                                 *)
O14 ==
  /\ V9 \cap RootAddrs = {}
  /\ V9 \cap V5 = {}
  /\ V9 \cap V2 = {}
  /\ V9 \subseteq V3

================================================================================
