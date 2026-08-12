---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* Bounded completion registry over an io_uring style submission ring.     *)
(*                                                                         *)
(* Ids         : finite set of reusable request slots.                     *)
(* MaxInflight : bound on simultaneously live registry entries (V5).       *)
(* MaxOps      : bound on the total number of issues, across slot reuse.   *)
(*                                                                         *)
(* V2  connection state       V11 per-slot request state                   *)
(* V7  per-slot op kind       V3  per-slot delivered CQE count (0..2)      *)
(* V9  per-slot "result was delivered to the caller"                       *)
(* V1  per-slot "buffer is pinned by the kernel"                           *)
(* V4  per-slot reuse generation                                           *)
(* V5  registry live counter  V6  total issue count                        *)
(* V10 kernel submitted counter                                            *)
(* V8  id/generation records of zero-copy notifications still owed after   *)
(*     a failure (late CQEs).                                              *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Ids, MaxInflight, MaxOps

VARIABLES V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8

(* Tuple of all variables. *)
O5 == <<V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

(* Connection states. *)
O2 == {"Connecting", "Handshaking", "Established", "TearingDown", "Down"}

(* Per-slot request states. *)
O7 == {"Unused", "Issued", "Completed", "Failed"}

(* Operation kinds. *)
O9 == {"None", "Zc", "NonZc"}

(* Ids of the requests that are currently live in the registry. *)
O13 == {i \in Ids : V11[i] = "Issued"}

(* Shape of a recorded late zero-copy notification. *)
O14 == [id : Ids, gen : 0..MaxOps]

--------------------------------------------------------------------------
(***************************************************************************)
(*                              Initial state                              *)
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

--------------------------------------------------------------------------
(***************************************************************************)
(*                          Connection lifecycle                           *)
(***************************************************************************)

(* Connecting -> Handshaking -> Established. *)
A2 ==
  /\ \/ /\ V2 = "Connecting"
        /\ V2' = "Handshaking"
     \/ /\ V2 = "Handshaking"
        /\ V2' = "Established"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

(* An established connection starts to tear down.  This may happen at any    *)
(* established instant.                                                      *)
A1 ==
  /\ V2 = "Established"
  /\ V2' = "TearingDown"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

(* Teardown finishes only once no request is outstanding any more. *)
A8 ==
  /\ V2 = "TearingDown"
  /\ O13 = {}
  /\ V2' = "Down"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

(* Reconnect.  Late zero-copy notifications recorded in V8 survive. *)
A10 ==
  /\ V2 = "Down"
  /\ V2' = "Connecting"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

--------------------------------------------------------------------------
(***************************************************************************)
(*                            Issuing a request                            *)
(***************************************************************************)

(* Reserve one registry entry and one ring entry, and pin the buffer. *)
A9(i, k) ==
  /\ V2 = "Established"
  /\ k \in {"Zc", "NonZc"}
  /\ V5 < MaxInflight
  /\ V6 < MaxOps
  /\ V11[i] = "Unused"
  /\ V11' = [V11 EXCEPT ![i] = "Issued"]
  /\ V7'  = [V7  EXCEPT ![i] = k]
  /\ V3'  = [V3  EXCEPT ![i] = 0]
  /\ V9'  = [V9  EXCEPT ![i] = FALSE]
  /\ V1'  = [V1  EXCEPT ![i] = TRUE]
  /\ V5'  = V5 + 1
  /\ V6'  = V6 + 1
  /\ V10' = V10 + 1
  /\ UNCHANGED <<V2, V4, V8>>

--------------------------------------------------------------------------
(***************************************************************************)
(*                          Normal CQE delivery                            *)
(***************************************************************************)

(* Zero-copy result CQE: the reply is recorded exactly once, but the      *)
(* request stays live in the registry and its buffer stays pinned until   *)
(* the notification arrives.                                              *)
A4(i) ==
  /\ V2 \in {"Established", "TearingDown"}
  /\ V11[i] = "Issued"
  /\ V7[i] = "Zc"
  /\ V3[i] = 0
  /\ V9[i] = FALSE
  /\ V3' = [V3 EXCEPT ![i] = 1]
  /\ V9' = [V9 EXCEPT ![i] = TRUE]
  /\ UNCHANGED <<V2, V11, V7, V1, V5, V4, V6, V10, V8>>

(* Zero-copy notification CQE: the request completes, the buffer is       *)
(* released and both live counters drop.                                  *)
A6(i) ==
  /\ V2 \in {"Established", "TearingDown"}
  /\ V11[i] = "Issued"
  /\ V7[i] = "Zc"
  /\ V3[i] = 1
  /\ V3'  = [V3  EXCEPT ![i] = 2]
  /\ V11' = [V11 EXCEPT ![i] = "Completed"]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V5'  = V5 - 1
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V9, V4, V6, V8>>

(* Ordinary CQE: result delivery, completion, unpin and both decrements   *)
(* happen in a single step.                                              *)
A3(i) ==
  /\ V2 \in {"Established", "TearingDown"}
  /\ V11[i] = "Issued"
  /\ V7[i] = "NonZc"
  /\ V3[i] = 0
  /\ V3'  = [V3  EXCEPT ![i] = 1]
  /\ V9'  = [V9  EXCEPT ![i] = TRUE]
  /\ V11' = [V11 EXCEPT ![i] = "Completed"]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V5'  = V5 - 1
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V4, V6, V8>>

--------------------------------------------------------------------------
(***************************************************************************)
(*                        Failure and slot recycling                       *)
(***************************************************************************)

(* Teardown fails one outstanding request.  No reply is ever handed to the  *)
(* caller.  A zero-copy send whose result CQE already arrived is still owed *)
(* its notification: the ring entry stays occupied and the (id, generation) *)
(* pair is remembered so that the late CQE can be recognised as stale.      *)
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

(* A stale notification is reaped.  It only frees a ring entry: the slot   *)
(* it names may already have been recycled and handed to a new occupant,   *)
(* so no per-slot state is touched (see O6).                              *)
A5(lc) ==
  /\ lc \in V8
  /\ V8'  = V8 \ {lc}
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V11, V7, V3, V9, V1, V5, V4, V6>>

(* Recycle a finished slot for reuse under a fresh generation. *)
A11(i) ==
  /\ V11[i] \in {"Completed", "Failed"}
  /\ V11' = [V11 EXCEPT ![i] = "Unused"]
  /\ V4'  = [V4  EXCEPT ![i] = V4[i] + 1]
  /\ V7'  = [V7  EXCEPT ![i] = "None"]
  /\ V3'  = [V3  EXCEPT ![i] = 0]
  /\ V9'  = [V9  EXCEPT ![i] = FALSE]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ UNCHANGED <<V2, V5, V6, V10, V8>>

--------------------------------------------------------------------------
(***************************************************************************)
(*                            Next and Spec                                *)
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
  \/ \E lc \in V8 : A5(lc)
  \/ \E i \in Ids : A11(i)

(* Only the three normal completion deliveries are fair, per id.  The      *)
(* connection lifecycle, issuing, failing, recycling and late-CQE reaping  *)
(* are all unfair.                                                         *)
Spec ==
  /\ Init
  /\ [][Next]_O5
  /\ \A i \in Ids : /\ WF_O5(A4(i))
                    /\ WF_O5(A6(i))
                    /\ WF_O5(A3(i))

--------------------------------------------------------------------------
(***************************************************************************)
(*                                Properties                               *)
(***************************************************************************)

(* Types / domains. *)
O15 ==
  /\ V2  \in O2
  /\ V11 \in [Ids -> O7]
  /\ V7  \in [Ids -> O9]
  /\ V3  \in [Ids -> 0..2]
  /\ V9  \in [Ids -> BOOLEAN]
  /\ V1  \in [Ids -> BOOLEAN]
  /\ V4  \in [Ids -> 0..MaxOps]
  /\ V5  \in 0..MaxInflight
  /\ V6  \in 0..MaxOps
  /\ V10 \in 0..MaxOps
  /\ V8  \subseteq O14

(* The registry counter is exactly the number of outstanding ids, and it    *)
(* never exceeds the capacity bound.                                        *)
O1 ==
  /\ V5 = Cardinality(O13)
  /\ V5 <= MaxInflight

(* The kernel submitted counter exceeds the registry counter by exactly the *)
(* number of zero-copy notifications that are still owed.                   *)
O10 == V10 = V5 + Cardinality(V8)

(* A recorded late notification never names a live new occupant of the      *)
(* slot: either the slot has already been recycled (strictly older          *)
(* generation) or it still sits in the failed state it was recorded in.     *)
O6 ==
  \A lc \in V8 :
     /\ lc.gen <= V4[lc.id]
     /\ \/ lc.gen < V4[lc.id]
        \/ /\ lc.gen = V4[lc.id]
           /\ V11[lc.id] = "Failed"
     /\ (V11[lc.id] = "Issued") => lc.gen < V4[lc.id]

(* Result contract: the reply is set exactly when the result CQE has been   *)
(* delivered, completed requests always carry one, and failures never       *)
(* invent one.                                                              *)
O4 ==
  \A i \in Ids :
     /\ V9[i] = (V3[i] >= 1)
     /\ (V11[i] = "Completed") => V9[i]
     /\ (V11[i] = "Unused") => (~V9[i] /\ V3[i] = 0)
     /\ (V11[i] = "Failed" /\ V7[i] = "NonZc") => ~V9[i]

(* Buffer lifetime: a buffer is pinned exactly while its request is live. *)
O11 == \A i \in Ids : V1[i] = (V11[i] = "Issued")

(* Zero-copy lifetime: the buffer of a zero-copy send stays pinned until    *)
(* the notification CQE, which is also when it completes; an ordinary send  *)
(* never takes a second CQE.                                                *)
O8 ==
  \A i \in Ids :
     /\ (V7[i] = "Zc" /\ V11[i] = "Issued" /\ V3[i] < 2) => V1[i]
     /\ (V7[i] = "Zc" /\ V11[i] = "Completed") => (V3[i] = 2 /\ ~V1[i])
     /\ (V7[i] = "NonZc" /\ V11[i] = "Completed") => (V3[i] = 1 /\ ~V1[i])
     /\ (V3[i] = 2) => (V7[i] = "Zc" /\ ~V1[i])

(* Structural consistency of connection state and slot state. *)
O12 ==
  /\ (V2 \in {"Connecting", "Handshaking", "Down"}) => (O13 = {} /\ V5 = 0)
  /\ \A i \in Ids : (V11[i] = "Unused") <=> (V7[i] = "None")
  /\ \A i \in Ids : (V7[i] = "NonZc") => V3[i] <= 1
  /\ V6 <= MaxOps

(* Every issued request eventually completes or fails. *)
O3 ==
  \A i \in Ids :
     (V11[i] = "Issued") ~> (V11[i] \in {"Completed", "Failed"})

==========================================================================
