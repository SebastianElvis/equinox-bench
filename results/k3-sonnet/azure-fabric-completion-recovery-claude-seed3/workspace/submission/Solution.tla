---------------------------- MODULE Solution ----------------------------
(* Bounded completion registry, io_uring submitted counter, reusable      *)
(* request slots, zero-copy buffer lifetime, and connection teardown /    *)
(* reconnect.                                                              *)

EXTENDS Naturals, FiniteSets

CONSTANTS Ids, MaxInflight, MaxOps

VARIABLES V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8

vars == <<V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

----------------------------------------------------------------------------
(* Domains *)

ConnStates == {"Connecting", "Handshaking", "Established", "TearingDown", "Down"}
ReqStatus  == {"Unused", "Issued", "Completed", "Failed"}
Kinds      == {"None", "Zc", "NonZc"}

----------------------------------------------------------------------------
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

----------------------------------------------------------------------------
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
  /\ \A i \in Ids : V11[i] # "Issued"
  /\ V2' = "Down"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

A10 ==
  /\ V2 = "Down"
  /\ V2' = "Connecting"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

----------------------------------------------------------------------------
(* Issuing a request *)

A9(i, k) ==
  /\ V2 = "Established"
  /\ k \in {"Zc", "NonZc"}
  /\ V5 < MaxInflight
  /\ V6 < MaxOps
  /\ V11[i] = "Unused"
  /\ V11' = [V11 EXCEPT ![i] = "Issued"]
  /\ V7'  = [V7  EXCEPT ![i] = k]
  /\ V1'  = [V1  EXCEPT ![i] = TRUE]
  /\ V3'  = [V3  EXCEPT ![i] = 0]
  /\ V9'  = [V9  EXCEPT ![i] = FALSE]
  /\ V5'  = V5 + 1
  /\ V10' = V10 + 1
  /\ V6'  = V6 + 1
  /\ UNCHANGED <<V2, V4, V8>>

----------------------------------------------------------------------------
(* Completion delivery *)

(* First (result) completion of a zero-copy send: leaves the request live *)
(* and pinned, records the reply exactly once.                            *)
A4(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i]  = "Zc"
  /\ V3[i]  = 0
  /\ V9' = [V9 EXCEPT ![i] = TRUE]
  /\ V3' = [V3 EXCEPT ![i] = 1]
  /\ UNCHANGED <<V2, V11, V7, V1, V5, V4, V6, V10, V8>>

(* Second (notification) completion of a zero-copy send: finishes it.     *)
A6(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i]  = "Zc"
  /\ V3[i]  = 1
  /\ V11' = [V11 EXCEPT ![i] = "Completed"]
  /\ V3'  = [V3  EXCEPT ![i] = 2]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V5'  = V5 - 1
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V9, V4, V6, V8>>

(* Single completion of an ordinary (non zero-copy) request: result       *)
(* delivery, completion, unpin, and both counter decrements together.     *)
A3(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i]  = "NonZc"
  /\ V3[i]  = 0
  /\ V11' = [V11 EXCEPT ![i] = "Completed"]
  /\ V9'  = [V9  EXCEPT ![i] = TRUE]
  /\ V3'  = [V3  EXCEPT ![i] = 1]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V5'  = V5 - 1
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V4, V6, V8>>

----------------------------------------------------------------------------
(* Failure during teardown *)

A7(i) ==
  /\ V2 = "TearingDown"
  /\ V11[i] = "Issued"
  /\ V11' = [V11 EXCEPT ![i] = "Failed"]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V5'  = V5 - 1
  /\ IF V7[i] = "Zc" /\ V3[i] = 1
     THEN /\ V8'  = V8 \union {[id |-> i, gen |-> V4[i]]}
          /\ V10' = V10
     ELSE /\ V8'  = V8
          /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V3, V9, V4, V6>>

----------------------------------------------------------------------------
(* Late completion queue entry (stale zero-copy notification) *)

A5(lc) ==
  /\ lc \in V8
  /\ V8'  = V8 \ {lc}
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V11, V7, V3, V9, V1, V5, V4, V6>>

----------------------------------------------------------------------------
(* Slot recycle *)

A11(i) ==
  /\ V11[i] \in {"Completed", "Failed"}
  /\ V11' = [V11 EXCEPT ![i] = "Unused"]
  /\ V7'  = [V7  EXCEPT ![i] = "None"]
  /\ V3'  = [V3  EXCEPT ![i] = 0]
  /\ V9'  = [V9  EXCEPT ![i] = FALSE]
  /\ V4'  = [V4  EXCEPT ![i] = V4[i] + 1]
  /\ UNCHANGED <<V2, V1, V5, V6, V10, V8>>

----------------------------------------------------------------------------

Next ==
  \/ A2 \/ A1 \/ A8 \/ A10
  \/ \E i \in Ids, k \in {"Zc", "NonZc"} : A9(i, k)
  \/ \E i \in Ids : A4(i)
  \/ \E i \in Ids : A6(i)
  \/ \E i \in Ids : A3(i)
  \/ \E i \in Ids : A7(i)
  \/ \E lc \in V8 : A5(lc)
  \/ \E i \in Ids : A11(i)

(* Weak fairness, separately for every id, on the three normal completion *)
(* delivery actions. Connection lifecycle, issue, failure, recycle, and   *)
(* late-CQE delivery are deliberately left unfair.                        *)
O5 == \A i \in Ids : /\ WF_vars(A3(i))
                      /\ WF_vars(A4(i))
                      /\ WF_vars(A6(i))

Spec == Init /\ [][Next]_vars /\ O5

----------------------------------------------------------------------------
(* Properties *)

(* O15: every variable stays within its declared domain. *)
O15 ==
  /\ V2  \in ConnStates
  /\ V11 \in [Ids -> ReqStatus]
  /\ V7  \in [Ids -> Kinds]
  /\ V3  \in [Ids -> 0..2]
  /\ V9  \in [Ids -> BOOLEAN]
  /\ V1  \in [Ids -> BOOLEAN]
  /\ V4  \in [Ids -> Nat]
  /\ V5  \in Nat
  /\ V6  \in Nat
  /\ V10 \in Nat
  /\ V8  \subseteq [id: Ids, gen: Nat]

(* O1: the registry counter equals the number of outstanding (issued)     *)
(* ids, and never exceeds the inflight capacity.                          *)
O1 ==
  /\ V5 = Cardinality({i \in Ids : V11[i] = "Issued"})
  /\ V5 <= MaxInflight

(* O10: the gap between the kernel-submitted counter and the registry     *)
(* counter is accounted for entirely by owed late notifications.          *)
O10 == V10 = V5 + Cardinality(V8)

(* O6: every recorded late notification's generation is no newer than    *)
(* the slot's current generation; equal means the notification still     *)
(* targets the live occupant, and less means the occupant is stale.       *)
O6 == \A r \in V8 : r.gen <= V4[r.id]

(* O4: a reply has been delivered exactly when at least one completion    *)
(* has been recorded for the slot. *)
O4 == \A i \in Ids : V9[i] = (V3[i] >= 1)

(* O11: a buffer is pinned exactly while its request is live (Issued). *)
O11 == \A i \in Ids : V1[i] = (V11[i] = "Issued")

(* O8: a zero-copy request's buffer remains pinned after its first        *)
(* completion, until its second (notification) completion arrives.       *)
O8 == \A i \in Ids :
        (V11[i] = "Issued" /\ V7[i] = "Zc" /\ V3[i] = 1) => V1[i]

(* O2: total issues never exceed the issue budget. *)
O2 == V6 <= MaxOps

(* O7: a slot's kind is None exactly when the slot is unused. *)
O7 == \A i \in Ids : (V11[i] = "Unused") <=> (V7[i] = "None")

(* O9: the recorded completion count never exceeds what a slot's kind     *)
(* can produce (two for zero-copy, one otherwise). *)
O9 == \A i \in Ids : V3[i] <= (IF V7[i] = "Zc" THEN 2 ELSE 1)

(* O12: the number of currently occupied slots never exceeds the total    *)
(* number of issues ever performed. *)
O12 == Cardinality({i \in Ids : V11[i] # "Unused"}) <= V6

(* O13: an issued request can only exist while the connection is          *)
(* established or tearing down. *)
O13 == \A i \in Ids : V11[i] = "Issued" => V2 \in {"Established", "TearingDown"}

(* O14: an unused slot carries no leftover result, pin, completion count, *)
(* or kind. *)
O14 == \A i \in Ids :
         V11[i] = "Unused" =>
           /\ V1[i] = FALSE
           /\ V9[i] = FALSE
           /\ V3[i] = 0
           /\ V7[i] = "None"

(* O3: every issued request eventually completes or fails. *)
O3 == \A i \in Ids : (V11[i] = "Issued") ~> (V11[i] \in {"Completed", "Failed"})

============================================================================
