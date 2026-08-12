---------------------------- MODULE Solution ----------------------------
(* Data-page allocation, reader pinning, deferred reclamation, and         *)
(* post-crash allocator rebuild beneath a B+tree.                         *)

EXTENDS Naturals, FiniteSets

CONSTANTS Key, LBA, Reader, MaxTxn, MaxSnapshots, NONE

VARIABLES V7, V1, V8, V6, V5, V3, V2, V9, V4

vars == <<V7, V1, V8, V6, V5, V3, V2, V9, V4>>

----------------------------------------------------------------------------
(* A registration/publication record: the reader identity, the commit    *)
(* counter captured at snapshot time, and the root mapping captured at   *)
(* snapshot time.                                                        *)
ReaderRecord == [id : Reader, txn : 1..MaxTxn, root : [Key -> LBA \cup {NONE}]]

(* The addresses reachable through a captured (or current) root. *)
Addrs(root) == {root[k] : k \in Key} \ {NONE}

(* An address is pinned iff some registering or published reader's       *)
(* captured root view still exposes it.                                  *)
IsPinned(a) == \E rec \in V6 \cup V8 : a \in Addrs(rec.root)

----------------------------------------------------------------------------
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

----------------------------------------------------------------------------
(* A7(k): allocate a free address, publish it as the new mapping for k,   *)
(* and bump the commit counter.  The replaced mapping (if any) is freed   *)
(* immediately when unpinned, otherwise it is retired into V5.            *)
A7(k) ==
  /\ V1 < MaxTxn
  /\ \E addr \in V2 :
       LET old == V7[k] IN
       /\ V7' = [V7 EXCEPT ![k] = addr]
       /\ V1' = V1 + 1
       /\ IF old = NONE
            THEN /\ V3' = V3 \cup {addr}
                 /\ V2' = V2 \ {addr}
                 /\ V5' = V5
            ELSE IF IsPinned(old)
                   THEN /\ V3' = V3 \cup {addr}
                        /\ V2' = V2 \ {addr}
                        /\ V5' = V5 \cup {old}
                   ELSE /\ V3' = (V3 \cup {addr}) \ {old}
                        /\ V2' = (V2 \ {addr}) \cup {old}
                        /\ V5' = V5
  /\ V4' = FALSE
  /\ UNCHANGED <<V8, V6, V9>>

(* A2: drain all pending retirements that are no longer pinned. *)
A2 ==
  /\ LET freed == {a \in V5 : ~IsPinned(a)} IN
       /\ freed # {}
       /\ V5' = V5 \ freed
       /\ V3' = V3 \ freed
       /\ V2' = V2 \cup freed
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V8, V6, V9>>

(* A8: speculatively reserve a free address for a write that has not     *)
(* committed yet; the root is untouched.                                 *)
A8 ==
  /\ \E addr \in V2 :
       /\ V9' = V9 \cup {addr}
       /\ V3' = V3 \cup {addr}
       /\ V2' = V2 \ {addr}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V8, V6, V5>>

(* A9: return a reservation belonging to a write that failed before      *)
(* commit. *)
A9 ==
  /\ \E addr \in V9 :
       /\ V9' = V9 \ {addr}
       /\ V3' = V3 \ {addr}
       /\ V2' = V2 \cup {addr}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V8, V6, V5>>

(* A4(k): remove an unpinned mapped address from the root, free it, and  *)
(* bump the commit counter. *)
A4(k) ==
  /\ V1 < MaxTxn
  /\ V7[k] # NONE
  /\ ~IsPinned(V7[k])
  /\ LET old == V7[k] IN
       /\ V7' = [V7 EXCEPT ![k] = NONE]
       /\ V3' = V3 \ {old}
       /\ V2' = V2 \cup {old}
  /\ V1' = V1 + 1
  /\ V4' = FALSE
  /\ UNCHANGED <<V8, V6, V5, V9>>

(* A1: register a new reader; it captures the current root and commit    *)
(* counter and, by that capture, immediately pins the addresses it sees. *)
A1 ==
  /\ Cardinality(V6 \cup V8) < MaxSnapshots
  /\ \E r \in Reader :
       /\ ~\E rec \in V6 \cup V8 : rec.id = r
       /\ V6' = V6 \cup {[id |-> r, txn |-> V1, root |-> V7]}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V8, V5, V3, V2, V9>>

(* A5: publish one registering record. *)
A5 ==
  /\ \E rec \in V6 :
       /\ V6' = V6 \ {rec}
       /\ V8' = V8 \cup {rec}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V5, V3, V2, V9>>

(* A3: remove one published reader without draining pending frees. *)
A3 ==
  /\ \E rec \in V8 :
       V8' = V8 \ {rec}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V6, V5, V3, V2, V9>>

(* A6: crash recovery.  All volatile reader state, pending retirements,  *)
(* and failed-write reservations are discarded, and the allocator        *)
(* bitmap is rebuilt to mark exactly the addresses reachable from V7.    *)
A6 ==
  /\ LET reach == Addrs(V7) IN
       /\ V3' = reach
       /\ V2' = LBA \ reach
  /\ V6' = {}
  /\ V8' = {}
  /\ V5' = {}
  /\ V9' = {}
  /\ V4' = TRUE
  /\ UNCHANGED <<V7, V1>>

----------------------------------------------------------------------------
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

Spec == Init /\ [][Next]_vars

----------------------------------------------------------------------------
(* Properties *)

(* O11: type correctness. *)
O11 ==
  /\ V7 \in [Key -> LBA \cup {NONE}]
  /\ V1 \in 1..MaxTxn
  /\ V8 \subseteq ReaderRecord
  /\ V6 \subseteq ReaderRecord
  /\ V5 \subseteq LBA
  /\ V3 \subseteq LBA
  /\ V2 \subseteq LBA
  /\ V9 \subseteq LBA
  /\ V4 \in BOOLEAN

(* O7: every address visible to a registering or published reader is    *)
(* still marked in use by the allocator (never handed back out).        *)
O7 == \A rec \in V6 \cup V8 : Addrs(rec.root) \subseteq V3

(* O4: V3 and V2 partition the address space. *)
O4 == /\ V3 \cup V2 = LBA
      /\ V3 \cap V2 = {}

(* O3: every address reachable from the current root is in use and is   *)
(* not awaiting drain in V5. *)
O3 == \A k \in Key : V7[k] # NONE => (V7[k] \in V3 /\ V7[k] \notin V5)

(* O10: whenever V4 marks a post-recovery state, the allocator bitmap    *)
(* exactly reflects the addresses reachable from V7. *)
O10 == V4 => (V3 = Addrs(V7) /\ V2 = LBA \ Addrs(V7))

(* O1: publication ordering -- a reader's captured commit counter never  *)
(* runs ahead of the current commit counter. *)
O1 == \A rec \in V6 \cup V8 : rec.txn <= V1

(* O14: failed-write reservations are disjoint from pending retirements  *)
(* and from the committed root. *)
O14 == /\ V9 \cap V5 = {}
       /\ V9 \cap Addrs(V7) = {}

============================================================================
