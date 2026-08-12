---------------------------- MODULE Solution ----------------------------
(* Bounded completion registry, io_uring submitted counter, reusable      *)
(* request slots, zero-copy buffer lifetime, and connection               *)
(* teardown/reconnect.                                                    *)

EXTENDS Naturals, FiniteSets

CONSTANTS Ids, MaxInflight, MaxOps

VARIABLES V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8

vars == <<V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

-----------------------------------------------------------------------------
(* Symbolic value domains *)

ConnStates == {"Connecting", "Handshaking", "Established", "TearingDown", "Down"}
ReqStates  == {"Unused", "Issued", "Completed", "Failed"}
Kinds      == {"None", "Zc", "NonZc"}

-----------------------------------------------------------------------------
(* Initial state *)

Init ==
  /\ V2  = "Connecting"
  /\ V11 = [i \in Ids |-> "Unused"]
  /\ V7  = [i \in Ids |-> "None"]
  /\ V3  = [i \in Ids |-> 0]
  /\ V9  = [i \in Ids |-> FALSE]
  /\ V1  = [i \in Ids |-> FALSE]
  /\ V4  = [i \in Ids |-> 0]
  /\ V5  = 0
  /\ V6  = 0
  /\ V10 = 0
  /\ V8  = {}

-----------------------------------------------------------------------------
(* Connection lifecycle *)

A2 ==
  \/ /\ V2 = "Connecting"
     /\ V2' = "Handshaking"
     /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>
  \/ /\ V2 = "Handshaking"
     /\ V2' = "Established"
     /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

A1 ==
  /\ V2 = "Established"
  /\ V2' = "TearingDown"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

A8 ==
  /\ V2 = "TearingDown"
  /\ V5 = 0
  /\ V2' = "Down"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

A10 ==
  /\ V2 = "Down"
  /\ V2' = "Connecting"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

-----------------------------------------------------------------------------
(* Issue, completion, failure, recycle *)

A9(i, k) ==
  /\ V2 = "Established"
  /\ V5 < MaxInflight
  /\ V6 < MaxOps
  /\ V11[i] = "Unused"
  /\ k \in {"Zc", "NonZc"}
  /\ V11' = [V11 EXCEPT ![i] = "Issued"]
  /\ V7'  = [V7  EXCEPT ![i] = k]
  /\ V1'  = [V1  EXCEPT ![i] = TRUE]
  /\ V5'  = V5 + 1
  /\ V6'  = V6 + 1
  /\ V10' = V10 + 1
  /\ UNCHANGED <<V2, V3, V9, V4, V8>>

(* First (result) completion for a zero-copy send: reply recorded, still live. *)
A4(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i]  = "Zc"
  /\ V9[i]  = FALSE
  /\ V9' = [V9 EXCEPT ![i] = TRUE]
  /\ V3' = [V3 EXCEPT ![i] = @ + 1]
  /\ UNCHANGED <<V2, V11, V7, V1, V5, V4, V6, V10, V8>>

(* Second (notification) completion for a zero-copy send: finalizes it. *)
A6(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i]  = "Zc"
  /\ V9[i]  = TRUE
  /\ V3[i]  = 1
  /\ V11' = [V11 EXCEPT ![i] = "Completed"]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V3'  = [V3  EXCEPT ![i] = @ + 1]
  /\ V5'  = V5 - 1
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V9, V4, V6, V8>>

(* Single completion for an ordinary (non zero-copy) operation. *)
A3(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i]  = "NonZc"
  /\ V9[i]  = FALSE
  /\ V9'  = [V9  EXCEPT ![i] = TRUE]
  /\ V11' = [V11 EXCEPT ![i] = "Completed"]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V3'  = [V3  EXCEPT ![i] = @ + 1]
  /\ V5'  = V5 - 1
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V4, V6, V8>>

(* Teardown fails an issued request; a zero-copy request that already saw   *)
(* its first completion still owes a late notification.                    *)
A7(i) ==
  /\ V2 = "TearingDown"
  /\ V11[i] = "Issued"
  /\ V11' = [V11 EXCEPT ![i] = "Failed"]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V5'  = V5 - 1
  /\ IF V7[i] = "Zc" /\ V3[i] = 1
       THEN /\ V8'  = V8 \cup {[id |-> i, gen |-> V4[i]]}
            /\ V10' = V10
       ELSE /\ V8'  = V8
            /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V3, V9, V4, V6>>

(* A late zero-copy notification is drained from the kernel ring. *)
A5(lc) ==
  /\ lc \in V8
  /\ V8'  = V8 \ {lc}
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V11, V7, V3, V9, V1, V5, V4, V6>>

(* A finished slot is recycled: bump its generation, clear its bookkeeping. *)
A11(i) ==
  /\ V11[i] \in {"Completed", "Failed"}
  /\ V11' = [V11 EXCEPT ![i] = "Unused"]
  /\ V7'  = [V7  EXCEPT ![i] = "None"]
  /\ V3'  = [V3  EXCEPT ![i] = 0]
  /\ V9'  = [V9  EXCEPT ![i] = FALSE]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V4'  = [V4  EXCEPT ![i] = @ + 1]
  /\ UNCHANGED <<V2, V5, V6, V10, V8>>

-----------------------------------------------------------------------------

Next ==
  \/ A2
  \/ A1
  \/ A8
  \/ A10
  \/ \E i \in Ids, k \in {"Zc", "NonZc"} : A9(i, k)
  \/ \E i \in Ids : A4(i)
  \/ \E i \in Ids : A6(i)
  \/ \E i \in Ids : A3(i)
  \/ \E i \in Ids : A7(i)
  \/ \E lc \in V8 : A5(lc)
  \/ \E i \in Ids : A11(i)

(* Weak fairness, per id, on the three normal completion-delivery actions  *)
(* only. Lifecycle, issue, failure, recycle, and late-CQE drain are not    *)
(* required to happen.                                                     *)
O5 == \A i \in Ids : WF_vars(A4(i)) /\ WF_vars(A6(i)) /\ WF_vars(A3(i))

Spec == Init /\ [][Next]_vars /\ O5

-----------------------------------------------------------------------------
(* Properties *)

(* O15: every function-valued variable has domain Ids and every field is   *)
(* drawn from its declared range; V8 is well-formed.                       *)
O15 ==
  /\ DOMAIN V11 = Ids  /\ DOMAIN V7 = Ids /\ DOMAIN V3 = Ids
  /\ DOMAIN V9  = Ids  /\ DOMAIN V1 = Ids /\ DOMAIN V4 = Ids
  /\ V2 \in ConnStates
  /\ \A i \in Ids : V11[i] \in ReqStates
  /\ \A i \in Ids : V7[i]  \in Kinds
  /\ \A i \in Ids : V3[i]  \in {0, 1, 2}
  /\ \A i \in Ids : V9[i]  \in BOOLEAN
  /\ \A i \in Ids : V1[i]  \in BOOLEAN
  /\ \A i \in Ids : V4[i]  \in Nat
  /\ V5  \in Nat /\ V6 \in Nat /\ V10 \in Nat
  /\ \A lc \in V8 : lc.id \in Ids /\ lc.gen \in Nat

(* O1: the registry live counter equals the number of outstanding ids and  *)
(* never exceeds MaxInflight. *)
O1 ==
  /\ V5 = Cardinality({i \in Ids : V11[i] = "Issued"})
  /\ V5 <= MaxInflight

(* O12: the total-issue counter never exceeds the MaxOps budget. *)
O12 == V6 <= MaxOps

(* O10: the kernel submitted counter exceeds the registry live counter     *)
(* exactly by the number of late notifications still owed.                 *)
O10 == V10 = V5 + Cardinality(V8)

(* O6: a stale (owed) notification can never match the generation of a     *)
(* live occupant currently issued in the same slot. *)
O6 == \A lc \in V8 : (V11[lc.id] = "Issued") => (V4[lc.id] # lc.gen)

(* O4: a result/reply is only ever recorded for a slot that has actually   *)
(* been issued (never for an Unused slot). *)
O4 == \A i \in Ids : V9[i] => V11[i] # "Unused"

(* O11: the buffer is pinned exactly while the slot is live (Issued). *)
O11 == \A i \in Ids : V1[i] <=> (V11[i] = "Issued")

(* O8: a completed slot received exactly the number of completions its     *)
(* kind demands: one for an ordinary op, two for a zero-copy send.         *)
O8 ==
  \A i \in Ids :
    V11[i] = "Completed" =>
      /\ (V7[i] = "NonZc" => V3[i] = 1)
      /\ (V7[i] = "Zc"    => V3[i] = 2)

(* O3: every issued request eventually completes or fails. *)
O3 == \A i \in Ids : V11[i] = "Issued" ~> V11[i] \in {"Completed", "Failed"}

=============================================================================
