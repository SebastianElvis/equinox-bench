---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* A bounded completion registry over an io_uring style submission ring.   *)
(*                                                                         *)
(* Ids        : the finite set of reusable request slots.                  *)
(* MaxInflight: bound on simultaneously live registry entries (and on the  *)
(*              number of entries the kernel ring may hold).               *)
(* MaxOps     : bound on the total number of issues across slot reuse.     *)
(*                                                                         *)
(* V2  : connection state                                                  *)
(* V11 : per-id request state (Unused / Issued / Completed / Failed)       *)
(* V7  : per-id operation kind (None / Zc / NonZc)                         *)
(* V3  : per-id number of completions consumed so far (0..2)               *)
(* V9  : per-id flag, TRUE once the result has been delivered to the user  *)
(* V1  : per-id flag, TRUE while the send buffer is pinned for the kernel  *)
(* V4  : per-id reuse generation                                           *)
(* V5  : registry live counter                                             *)
(* V6  : total number of issues so far                                     *)
(* V10 : kernel submitted counter                                          *)
(* V8  : id/generation records of zero-copy notifications still owed       *)
(*       after a failure (late CQEs)                                       *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Ids, MaxInflight, MaxOps

VARIABLES V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8

(* The tuple of all variables. *)
O5 == <<V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

(***************************************************************************)
(* Domains and derived sets.                                               *)
(***************************************************************************)

(* Connection states. *)
O13 == {"Connecting", "Handshaking", "Established", "TearingDown", "Down"}

(* Request states and operation kinds. *)
O14 == {"Unused", "Issued", "Completed", "Failed"}

(* Outstanding (live) registry occupants. *)
O2 == {i \in Ids : V11[i] = "Issued"}

(* Ids whose buffer is currently pinned for the kernel. *)
O7 == {i \in Ids : V1[i]}

(* Ids that still owe a late zero-copy notification. *)
O9 == {lc.id : lc \in V8}

(***************************************************************************)
(* Initial state.                                                          *)
(***************************************************************************)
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

(***************************************************************************)
(* Connection lifecycle.                                                   *)
(***************************************************************************)

(* Connecting -> Handshaking -> Established. *)
A2 ==
  /\ \/ /\ V2 = "Connecting"
        /\ V2' = "Handshaking"
     \/ /\ V2 = "Handshaking"
        /\ V2' = "Established"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

(* Established -> TearingDown. *)
A1 ==
  /\ V2 = "Established"
  /\ V2' = "TearingDown"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

(* TearingDown -> Down, only once nothing is outstanding any more. *)
A8 ==
  /\ V2 = "TearingDown"
  /\ O2 = {}
  /\ V5 = 0
  /\ V2' = "Down"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

(* Down -> Connecting.  Late notifications owed by the kernel survive. *)
A10 ==
  /\ V2 = "Down"
  /\ V2' = "Connecting"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

(***************************************************************************)
(* Issuing a request on an unused slot.                                    *)
(***************************************************************************)
A9(i, k) ==
  /\ V2 = "Established"
  /\ k \in {"Zc", "NonZc"}
  /\ V11[i] = "Unused"
  /\ V5 < MaxInflight          \* registry capacity
  /\ V10 < MaxInflight         \* ring capacity
  /\ V6 < MaxOps               \* issue budget
  /\ V11' = [V11 EXCEPT ![i] = "Issued"]
  /\ V7'  = [V7  EXCEPT ![i] = k]
  /\ V3'  = [V3  EXCEPT ![i] = 0]
  /\ V9'  = [V9  EXCEPT ![i] = FALSE]
  /\ V1'  = [V1  EXCEPT ![i] = TRUE]
  /\ V5'  = V5 + 1
  /\ V10' = V10 + 1
  /\ V6'  = V6 + 1
  /\ UNCHANGED <<V2, V4, V8>>

(***************************************************************************)
(* Normal completion delivery.  These may be consumed in any connection    *)
(* state: the kernel keeps posting CQEs for what it already accepted.      *)
(***************************************************************************)

(* Zero-copy result CQE: the reply is set exactly once, but the request    *)
(* stays live and its buffer stays pinned until the notification.          *)
A4(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i] = "Zc"
  /\ V3[i] = 0
  /\ ~V9[i]
  /\ V3' = [V3 EXCEPT ![i] = 1]
  /\ V9' = [V9 EXCEPT ![i] = TRUE]
  /\ UNCHANGED <<V2, V11, V7, V1, V5, V4, V6, V10, V8>>

(* Zero-copy notification CQE: completes the request, unpins the buffer    *)
(* and releases both the registry entry and the ring entry.                *)
A6(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i] = "Zc"
  /\ V3[i] = 1
  /\ V9[i]
  /\ V11' = [V11 EXCEPT ![i] = "Completed"]
  /\ V3'  = [V3  EXCEPT ![i] = 2]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V5'  = V5 - 1
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V9, V4, V6, V8>>

(* Ordinary (non zero-copy) CQE: result delivery, completion, unpin and    *)
(* both decrements happen in a single step.                                *)
A3(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i] = "NonZc"
  /\ V3[i] = 0
  /\ ~V9[i]
  /\ V11' = [V11 EXCEPT ![i] = "Completed"]
  /\ V3'  = [V3  EXCEPT ![i] = 1]
  /\ V9'  = [V9  EXCEPT ![i] = TRUE]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V5'  = V5 - 1
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V4, V6, V8>>

(***************************************************************************)
(* Failing a request while the connection tears down.  No reply is set.    *)
(* A zero-copy request that already consumed its result CQE still owes a   *)
(* notification: the kernel keeps its ring entry, and the record carries   *)
(* the generation the slot had when it failed.                             *)
(***************************************************************************)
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

(***************************************************************************)
(* A late zero-copy notification finally arrives.  It only releases the    *)
(* ring entry; its stale generation keeps it away from any new occupant of *)
(* the slot.                                                               *)
(***************************************************************************)
A5(lc) ==
  /\ lc \in V8
  /\ V8'  = V8 \ {lc}
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V11, V7, V3, V9, V1, V5, V4, V6>>

(***************************************************************************)
(* Recycling a finished slot: it becomes unused at the next generation,    *)
(* without touching either live counter.                                   *)
(***************************************************************************)
A11(i) ==
  /\ V11[i] \in {"Completed", "Failed"}
  /\ V11' = [V11 EXCEPT ![i] = "Unused"]
  /\ V7'  = [V7  EXCEPT ![i] = "None"]
  /\ V3'  = [V3  EXCEPT ![i] = 0]
  /\ V9'  = [V9  EXCEPT ![i] = FALSE]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V4'  = [V4  EXCEPT ![i] = V4[i] + 1]
  /\ UNCHANGED <<V2, V5, V6, V10, V8>>

(***************************************************************************)
(* Next-state relation and specification.                                  *)
(***************************************************************************)
Next ==
  \/ A2
  \/ A1
  \/ A8
  \/ A10
  \/ \E i \in Ids : \E k \in {"Zc", "NonZc"} : A9(i, k)
  \/ \E i \in Ids : A4(i)
  \/ \E i \in Ids : A6(i)
  \/ \E i \in Ids : A3(i)
  \/ \E i \in Ids : A7(i)
  \/ \E i \in Ids : A11(i)
  \/ \E lc \in V8 : A5(lc)

(* Only the three normal completion deliveries are fair, per id.          *)
Spec ==
  /\ Init
  /\ [][Next]_O5
  /\ \A i \in Ids : WF_O5(A4(i))
  /\ \A i \in Ids : WF_O5(A6(i))
  /\ \A i \in Ids : WF_O5(A3(i))

(***************************************************************************)
(* Type correctness.                                                       *)
(***************************************************************************)
O15 ==
  /\ V2 \in O13
  /\ V11 \in [Ids -> O14]
  /\ V7 \in [Ids -> {"None", "Zc", "NonZc"}]
  /\ V3 \in [Ids -> 0..2]
  /\ V9 \in [Ids -> BOOLEAN]
  /\ V1 \in [Ids -> BOOLEAN]
  /\ V4 \in [Ids -> 0..MaxOps]
  /\ V5 \in 0..MaxInflight
  /\ V6 \in 0..MaxOps
  /\ V10 \in 0..MaxInflight
  /\ \A lc \in V8 : lc \in [id : Ids, gen : 0..MaxOps]

(***************************************************************************)
(* The registry counter agrees with the outstanding ids, and capacity is   *)
(* respected.                                                              *)
(***************************************************************************)
O1 ==
  /\ V5 = Cardinality(O2)
  /\ V5 <= MaxInflight

(***************************************************************************)
(* The kernel submitted counter exceeds the registry counter exactly by    *)
(* the number of late notifications still owed.                            *)
(***************************************************************************)
O10 ==
  /\ V10 = V5 + Cardinality(V8)
  /\ V10 <= MaxInflight

(***************************************************************************)
(* A pending late notification never refers to a live occupant of its      *)
(* slot: either the slot has already been recycled (strictly older         *)
(* generation) or it still holds the failed request itself.                *)
(***************************************************************************)
O6 ==
  /\ \A lc \in V8 :
       \/ lc.gen < V4[lc.id]
       \/ /\ lc.gen = V4[lc.id]
          /\ V11[lc.id] = "Failed"
  /\ \A lc \in V8 : lc.gen = V4[lc.id] => V11[lc.id] # "Issued"
  /\ \A lc1, lc2 \in V8 : (lc1.id = lc2.id /\ lc1.gen = lc2.gen) => lc1 = lc2

(***************************************************************************)
(* Result contract: the reply is set exactly when a result CQE has been    *)
(* consumed, a completed request always carries its reply, and a failed    *)
(* request never gains one.                                                *)
(***************************************************************************)
O4 ==
  /\ \A i \in Ids : V9[i] <=> V3[i] >= 1
  /\ \A i \in Ids : V11[i] = "Completed" => V9[i]
  /\ \A i \in Ids : V11[i] = "Unused" => (~V9[i] /\ V3[i] = 0 /\ V7[i] = "None")
  /\ \A i \in Ids : (V11[i] = "Failed" /\ V7[i] = "NonZc") => ~V9[i]
  /\ \A i \in Ids : (V11[i] = "Failed" /\ V3[i] = 0) => ~V9[i]

(***************************************************************************)
(* Buffer lifetime: a buffer is pinned exactly while its request is live.  *)
(***************************************************************************)
O11 ==
  /\ \A i \in Ids : V1[i] <=> V11[i] = "Issued"
  /\ O7 = O2

(***************************************************************************)
(* Zero-copy buffer lifetime: a zero-copy buffer stays pinned until the    *)
(* notification, and completion counts match the operation kind.           *)
(***************************************************************************)
O8 ==
  /\ \A i \in Ids : (V11[i] = "Issued" /\ V7[i] = "Zc" /\ V3[i] < 2) => V1[i]
  /\ \A i \in Ids : V3[i] = 2 => (V7[i] = "Zc" /\ ~V1[i] /\ V11[i] # "Issued")
  /\ \A i \in Ids : (V11[i] = "Completed" /\ V7[i] = "Zc") => V3[i] = 2
  /\ \A i \in Ids : (V11[i] = "Completed" /\ V7[i] = "NonZc") => V3[i] = 1
  /\ \A i \in Ids : V11[i] \in {"Issued", "Completed", "Failed"} => V7[i] # "None"

(***************************************************************************)
(* Global bounds (also usable as a state constraint).                      *)
(***************************************************************************)
O12 ==
  /\ V5 <= MaxInflight
  /\ V10 <= MaxInflight
  /\ V6 <= MaxOps
  /\ Cardinality(V8) <= MaxInflight
  /\ \A i \in Ids : V4[i] <= V6
  /\ V5 <= V6

(***************************************************************************)
(* Liveness: every issued request eventually completes or fails.           *)
(***************************************************************************)
O3 ==
  \A i \in Ids :
    [](V11[i] = "Issued" => <>(V11[i] \in {"Completed", "Failed"}))

=============================================================================
