---------------------------- MODULE Solution ----------------------------
(* Data-page allocation, reader pinning, deferred reclamation, and         *)
(* post-crash allocator rebuild beneath a B+tree.                          *)

EXTENDS Naturals, FiniteSets

CONSTANTS Key, LBA, Reader, MaxTxn, MaxSnapshots, NONE

ASSUME /\ Key # {}
       /\ LBA # {}
       /\ MaxTxn \in Nat \ {0}
       /\ MaxSnapshots \in Nat
       /\ NONE \notin LBA

VARIABLES V7, V1, V8, V6, V5, V3, V2, V9, V4

vars == <<V7, V1, V8, V6, V5, V3, V2, V9, V4>>

-----------------------------------------------------------------------------
(* Types *)

RootView == [Key -> LBA \cup {NONE}]

ReaderRecord == [id: Reader, txn: 1..MaxTxn, root: RootView]

-----------------------------------------------------------------------------
(* Helper operators *)

(* Addresses currently reachable from the committed root. *)
Reachable == {V7[k] : k \in Key} \ {NONE}

(* All live (registering or published) reader records. *)
LiveRecords == V6 \cup V8

(* An address is pinned when some live reader's captured view exposes it. *)
Pinned(a) == \E rec \in LiveRecords : \E k \in Key : rec.root[k] = a

-----------------------------------------------------------------------------
(* Initial state *)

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
(* Actions *)

(* Allocate a free address, commit it as the new mapping for k, bump V1.   *)
(* An old, unpinned mapping is freed immediately; a pinned one is retired. *)
A7(k) ==
  /\ V1 < MaxTxn
  /\ V2 # {}
  /\ \E addr \in V2 :
       LET old == V7[k]
           reclaimNow == old # NONE /\ ~Pinned(old)
           retireNow  == old # NONE /\ Pinned(old)
       IN /\ V7' = [V7 EXCEPT ![k] = addr]
          /\ V1' = V1 + 1
          /\ V3' = (V3 \cup {addr}) \ (IF reclaimNow THEN {old} ELSE {})
          /\ V2' = (V2 \ {addr}) \cup (IF reclaimNow THEN {old} ELSE {})
          /\ V5' = IF retireNow THEN V5 \cup {old} ELSE V5
          /\ UNCHANGED <<V6, V8, V9>>
  /\ V4' = FALSE

(* Free every pending (retired) address whose pin count has dropped to 0. *)
A2 ==
  LET freed == {a \in V5 : ~Pinned(a)}
  IN /\ V5' = V5 \ freed
     /\ V3' = V3 \ freed
     /\ V2' = V2 \cup freed
     /\ UNCHANGED <<V7, V1, V6, V8, V9>>
     /\ V4' = FALSE

(* Reserve a free address for a write that has not committed yet. *)
A8 ==
  /\ V2 # {}
  /\ \E addr \in V2 :
       /\ V9' = V9 \cup {addr}
       /\ V3' = V3 \cup {addr}
       /\ V2' = V2 \ {addr}
  /\ UNCHANGED <<V7, V1, V6, V8, V5>>
  /\ V4' = FALSE

(* Return a reservation of a failed write, freeing its address. *)
A9 ==
  /\ V9 # {}
  /\ \E addr \in V9 :
       /\ V9' = V9 \ {addr}
       /\ V3' = V3 \ {addr}
       /\ V2' = V2 \cup {addr}
  /\ UNCHANGED <<V7, V1, V6, V8, V5>>
  /\ V4' = FALSE

(* Remove an unpinned mapped address from the root and free it directly. *)
A4(k) ==
  /\ V1 < MaxTxn
  /\ V7[k] # NONE
  /\ ~Pinned(V7[k])
  /\ LET addr == V7[k]
     IN /\ V7' = [V7 EXCEPT ![k] = NONE]
        /\ V1' = V1 + 1
        /\ V3' = V3 \ {addr}
        /\ V2' = V2 \cup {addr}
  /\ UNCHANGED <<V6, V8, V5, V9>>
  /\ V4' = FALSE

(* Register a fresh reader: capture the root/txn and pin before publish. *)
A1 ==
  /\ Cardinality(LiveRecords) < MaxSnapshots
  /\ \E r \in Reader :
       /\ r \notin {rec.id : rec \in LiveRecords}
       /\ V6' = V6 \cup {[id |-> r, txn |-> V1, root |-> V7]}
  /\ UNCHANGED <<V7, V1, V8, V5, V3, V2, V9>>
  /\ V4' = FALSE

(* Publish one registering reader record. *)
A5 ==
  /\ V6 # {}
  /\ \E rec \in V6 :
       /\ V6' = V6 \ {rec}
       /\ V8' = V8 \cup {rec}
  /\ UNCHANGED <<V7, V1, V5, V3, V2, V9>>
  /\ V4' = FALSE

(* Remove one published reader without draining pending frees. *)
A3 ==
  /\ V8 # {}
  /\ \E rec \in V8 :
       V8' = V8 \ {rec}
  /\ UNCHANGED <<V7, V1, V6, V5, V3, V2, V9>>
  /\ V4' = FALSE

(* Crash recovery: drop all volatile state and rebuild the bitmap from the *)
(* committed root. *)
A6 ==
  /\ V6' = {}
  /\ V8' = {}
  /\ V9' = {}
  /\ V5' = {}
  /\ V3' = Reachable
  /\ V2' = LBA \ Reachable
  /\ V4' = TRUE
  /\ UNCHANGED <<V7, V1>>

-----------------------------------------------------------------------------

Next ==
  \/ \E k \in Key : A7(k)
  \/ A2
  \/ A8
  \/ A9
  \/ \E k \in Key : A4(k)
  \/ A1
  \/ A5
  \/ A3
  \/ A6

Spec == Init /\ [][Next]_vars

-----------------------------------------------------------------------------
(* Properties *)

(* Type correctness. *)
O2 ==
  /\ V7 \in RootView
  /\ V1 \in 1..MaxTxn
  /\ V6 \subseteq ReaderRecord
  /\ V8 \subseteq ReaderRecord
  /\ V5 \subseteq LBA
  /\ V3 \subseteq LBA
  /\ V2 \subseteq LBA
  /\ V9 \subseteq LBA
  /\ V4 \in BOOLEAN

(* Publication ordering: a reader identity is never simultaneously        *)
(* registering and published.                                             *)
O1 ==
  {rec.id : rec \in V6} \cap {rec.id : rec \in V8} = {}

(* Every current root address is in use and is never also awaiting        *)
(* deferred reclamation. *)
O3 ==
  \A k \in Key : V7[k] # NONE => (V7[k] \in V3 /\ V7[k] \notin V5)

(* V3 and V2 always partition the address space. *)
O4 ==
  /\ V3 \cap V2 = {}
  /\ V3 \cup V2 = LBA

(* A live reader's captured transaction never exceeds the current counter. *)
O5 ==
  \A rec \in LiveRecords : rec.txn <= V1

(* Per-address instance of O7: an address visible to a live reader is     *)
(* protected from the free set. *)
O8(lba) ==
  (\E rec \in LiveRecords : \E k \in Key : rec.root[k] = lba) => lba \notin V2

(* Per-reader instance of O6: reader r has at most one live record. *)
O9(r) ==
  Cardinality({rec \in LiveRecords : rec.id = r}) <= 1

(* Every reader identity has at most one live record. *)
O6 ==
  \A r \in Reader : O9(r)

(* Every address visible to a registering or published reader is          *)
(* protected from the free set. *)
O7 ==
  \A lba \in LBA : O8(lba)

(* Immediately after recovery, the rebuilt bitmap is exactly the          *)
(* reachable-from-root set (in use) and its complement (free).            *)
O10 ==
  V4 => (V3 = Reachable /\ V2 = LBA \ Reachable)

(* MaxSnapshots bounds the number of live readers. *)
O11 ==
  Cardinality(LiveRecords) <= MaxSnapshots

(* MaxTxn bounds the commit counter. *)
O12 ==
  V1 <= MaxTxn

(* Addresses awaiting deferred reclamation remain marked in use. *)
O13 ==
  V5 \subseteq V3

(* Failed-write reservations never overlap committed root addresses or    *)
(* pending retirements, and are always marked in use. *)
O14 ==
  /\ V9 \cap Reachable = {}
  /\ V9 \cap V5 = {}
  /\ V9 \subseteq V3

=============================================================================
