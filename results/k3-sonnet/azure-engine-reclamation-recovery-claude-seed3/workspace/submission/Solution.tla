---------------------------- MODULE Solution ----------------------------
(* Data-page allocation, reader pinning, deferred reclamation, and         *)
(* post-crash allocator rebuild beneath a B+tree.                         *)

EXTENDS Naturals, FiniteSets

CONSTANTS Key, LBA, Reader, MaxTxn, MaxSnapshots, NONE

ASSUME NONE \notin LBA

VARIABLES V7, V1, V8, V6, V5, V3, V2, V9, V4

vars == <<V7, V1, V8, V6, V5, V3, V2, V9, V4>>

Addr == LBA \cup {NONE}

ReaderRecord == [id : Reader, txn : 1..MaxTxn, root : [Key -> Addr]]

----------------------------------------------------------------------------
(* Helper operators *)

ReachableAddrs == {V7[k] : k \in Key} \ {NONE}

(* O8(lba): lba is pinned by some registering or published reader. *)
O8(lba) == \E rec \in V6 \cup V8 : \E k \in Key : rec.root[k] = lba

(* O9(r): reader identity r currently owns a registering or published record. *)
O9(r) == \E rec \in V6 \cup V8 : rec.id = r

----------------------------------------------------------------------------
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

----------------------------------------------------------------------------
(* Transitions *)

(* A7(k): allocate a free address, commit it as the new mapping for k,   *)
(* and increment the commit counter.  The replaced mapping is freed      *)
(* immediately if unpinned, otherwise it is retired into V5.             *)
A7(k) ==
  /\ V1 < MaxTxn
  /\ V2 # {}
  /\ \E addr \in V2 :
       LET old == V7[k] IN
       /\ V7' = [V7 EXCEPT ![k] = addr]
       /\ V1' = V1 + 1
       /\ IF old = NONE
            THEN /\ V3' = V3 \cup {addr}
                 /\ V2' = V2 \ {addr}
                 /\ V5' = V5
            ELSE IF O8(old)
              THEN /\ V3' = V3 \cup {addr}
                   /\ V2' = V2 \ {addr}
                   /\ V5' = V5 \cup {old}
              ELSE /\ V3' = (V3 \cup {addr}) \ {old}
                   /\ V2' = (V2 \ {addr}) \cup {old}
                   /\ V5' = V5
  /\ V4' = FALSE
  /\ UNCHANGED <<V6, V8, V9>>

(* A2: free all pending (retired) addresses whose current pin count is zero. *)
A2 ==
  /\ LET freed == {a \in V5 : ~O8(a)} IN
       /\ freed # {}
       /\ V5' = V5 \ freed
       /\ V3' = V3 \ freed
       /\ V2' = V2 \cup freed
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V8, V6, V9>>

(* A8: reserve a free address for a write that may still fail before commit. *)
A8 ==
  /\ V2 # {}
  /\ \E addr \in V2 :
       /\ V9' = V9 \cup {addr}
       /\ V3' = V3 \cup {addr}
       /\ V2' = V2 \ {addr}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V8, V6, V5>>

(* A9: return (free) a previously reserved, never-published address. *)
A9 ==
  /\ V9 # {}
  /\ \E addr \in V9 :
       /\ V9' = V9 \ {addr}
       /\ V3' = V3 \ {addr}
       /\ V2' = V2 \cup {addr}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V8, V6, V5>>

(* A4(k): remove an unpinned mapped address from the root, free it, and  *)
(* increment the commit counter. *)
A4(k) ==
  /\ V1 < MaxTxn
  /\ V7[k] # NONE
  /\ ~O8(V7[k])
  /\ LET old == V7[k] IN
       /\ V7' = [V7 EXCEPT ![k] = NONE]
       /\ V1' = V1 + 1
       /\ V3' = V3 \ {old}
       /\ V2' = V2 \cup {old}
  /\ V4' = FALSE
  /\ UNCHANGED <<V8, V6, V5, V9>>

(* A1: an unused reader identity captures the current root and           *)
(* transaction, establishing its pin before publication. *)
A1 ==
  /\ Cardinality(V6 \cup V8) < MaxSnapshots
  /\ \E r \in Reader :
       /\ ~O9(r)
       /\ V6' = V6 \cup {[id |-> r, txn |-> V1, root |-> V7]}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V8, V5, V3, V2, V9>>

(* A5: publish one registering record. *)
A5 ==
  /\ V6 # {}
  /\ \E rec \in V6 :
       /\ V6' = V6 \ {rec}
       /\ V8' = V8 \cup {rec}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V5, V3, V2, V9>>

(* A3: drop one published reader without directly draining pending frees. *)
A3 ==
  /\ V8 # {}
  /\ \E rec \in V8 :
       V8' = V8 \ {rec}
  /\ V4' = FALSE
  /\ UNCHANGED <<V7, V1, V6, V5, V3, V2, V9>>

(* A6: crash recovery.  All ephemeral reader and allocator state is       *)
(* discarded; the bitmap is rebuilt from the addresses reachable from the *)
(* preserved root. *)
A6 ==
  /\ V6' = {}
  /\ V8' = {}
  /\ V5' = {}
  /\ V9' = {}
  /\ V3' = ReachableAddrs
  /\ V2' = LBA \ ReachableAddrs
  /\ V4' = TRUE
  /\ UNCHANGED <<V7, V1>>

----------------------------------------------------------------------------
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

----------------------------------------------------------------------------
(* Properties *)

(* O1: publication ordering -- a reader identity is never simultaneously  *)
(* registering and published. *)
O1 == \A r \in Reader :
        ~((\E rec \in V6 : rec.id = r) /\ (\E rec \in V8 : rec.id = r))

(* O3: every address currently reachable from the root is in use and is  *)
(* not awaiting reclamation. *)
O3 == \A k \in Key : V7[k] # NONE => (V7[k] \in V3 /\ V7[k] \notin V5)

(* O4: V3 and V2 partition the allocator address space. *)
O4 == (V3 \cup V2 = LBA) /\ (V3 \cap V2 = {})

(* O7: every address visible through a registering or published reader's *)
(* captured view is protected (kept in use). *)
O7 == \A rec \in V6 \cup V8 : \A k \in Key : rec.root[k] # NONE => rec.root[k] \in V3

(* O10: right after recovery, the rebuilt bitmap exactly reflects         *)
(* reachability from the preserved root. *)
O10 == V4 => (V3 = ReachableAddrs /\ V2 = LBA \ ReachableAddrs)

(* O11: type correctness. *)
TypeOK ==
  /\ V7 \in [Key -> Addr]
  /\ V1 \in 1..MaxTxn
  /\ V8 \subseteq ReaderRecord
  /\ V6 \subseteq ReaderRecord
  /\ V5 \subseteq LBA
  /\ V3 \subseteq LBA
  /\ V2 \subseteq LBA
  /\ V9 \subseteq LBA
  /\ V4 \in BOOLEAN
O11 == TypeOK

(* O14: failed-write reservations never overlap committed root addresses *)
(* or addresses pending reclamation. *)
O14 == (V9 \cap ReachableAddrs = {}) /\ (V9 \cap V5 = {})

(* O2: retired (still-pinned) addresses remain allocated until freed. *)
O2 == V5 \subseteq V3

(* O5: reserved-but-uncommitted addresses remain allocated until         *)
(* returned. *)
O5 == V9 \subseteq V3

(* O6: no address is simultaneously free and pinned by a live reader. *)
O6 == \A a \in LBA : O8(a) => a \notin V2

(* O12: every captured transaction number is within the valid range. *)
O12 == \A rec \in V6 \cup V8 : rec.txn \in 1..MaxTxn

(* O13: the number of live (registering or published) readers never      *)
(* exceeds the configured bound. *)
O13 == Cardinality(V6 \cup V8) <= MaxSnapshots

============================================================================
