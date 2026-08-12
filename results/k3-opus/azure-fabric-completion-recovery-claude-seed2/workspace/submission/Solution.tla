---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* A bounded completion registry over reusable request slots on top of an  *)
(* io_uring style submission ring, with zero-copy buffer lifetime and      *)
(* connection teardown / reconnect.                                        *)
(*                                                                         *)
(*   V2  connection state                                                  *)
(*   V11 per-slot request state                                            *)
(*   V7  per-slot operation kind                                           *)
(*   V3  per-slot number of completions seen (0..2)                        *)
(*   V9  per-slot flag: the result was delivered to the caller             *)
(*   V1  per-slot flag: the send buffer is pinned by the kernel            *)
(*   V4  per-slot reuse generation                                         *)
(*   V5  registry live counter                                             *)
(*   V6  total number of issues across slot reuse                          *)
(*   V10 kernel submitted counter (ring entries not yet retired)           *)
(*   V8  id/generation records of zero-copy notifications still owed       *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Ids,          \* finite set of reusable request slots
          MaxInflight,  \* bound on simultaneously live registry entries
          MaxOps        \* bound on all issues, across slot reuse

VARIABLES V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8

\* Tuple of all variables.
O5 == <<V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

(***************************************************************************)
(* Domains and derived quantities                                          *)
(***************************************************************************)

\* Connection states.
O2 == {"Connecting", "Handshaking", "Established", "TearingDown", "Down"}

\* Request states of a slot.
O7 == {"Unused", "Issued", "Completed", "Failed"}

\* Operation kinds.
O9 == {"None", "Zc", "NonZc"}

\* Records describing a still owed zero-copy notification.
O14 == [id : Ids, gen : 0..MaxOps]

\* Slots holding a request that is still live in the registry.
O13 == {i \in Ids : V11[i] = "Issued"}

(***************************************************************************)
(* Initial predicate                                                       *)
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
(* Connection lifecycle                                                    *)
(***************************************************************************)

\* Connecting -> Handshaking -> Established.
A2 ==
  /\ V2 \in {"Connecting", "Handshaking"}
  /\ V2' = IF V2 = "Connecting" THEN "Handshaking" ELSE "Established"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

\* Teardown may start at any established instant.
A1 ==
  /\ V2 = "Established"
  /\ V2' = "TearingDown"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

\* The connection is down once no request is outstanding any more.
A8 ==
  /\ V2 = "TearingDown"
  /\ O13 = {}
  /\ V2' = "Down"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

\* Reconnect; late notifications owed by the kernel are *not* discarded.
A10 ==
  /\ V2 = "Down"
  /\ V2' = "Connecting"
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

(***************************************************************************)
(* Issuing a request                                                       *)
(***************************************************************************)

\* Reserve registry and ring capacity, pin the buffer, occupy slot i.
A9(i, k) ==
  /\ V2 = "Established"
  /\ k \in {"Zc", "NonZc"}
  /\ V11[i] = "Unused"
  /\ V5 < MaxInflight
  /\ V6 < MaxOps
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
(* Completions                                                             *)
(***************************************************************************)

\* First completion of a zero-copy send: the result is delivered exactly
\* once, but the request stays live and its buffer stays pinned.
A4(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i] = "Zc"
  /\ V3[i] = 0
  /\ V3' = [V3 EXCEPT ![i] = 1]
  /\ V9' = [V9 EXCEPT ![i] = TRUE]
  /\ UNCHANGED <<V2, V11, V7, V1, V5, V4, V6, V10, V8>>

\* Notification completion of a zero-copy send: the request completes, the
\* buffer is released and both live counters drop.
A6(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i] = "Zc"
  /\ V3[i] = 1
  /\ V3'  = [V3  EXCEPT ![i] = 2]
  /\ V11' = [V11 EXCEPT ![i] = "Completed"]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V5'  = V5 - 1
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V9, V4, V6, V8>>

\* Single completion of an ordinary operation: result delivery, completion,
\* unpin and both decrements happen in one step.
A3(i) ==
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

(***************************************************************************)
(* Failure, late notifications and slot recycling                          *)
(***************************************************************************)

\* Teardown fails one outstanding request: no reply is delivered.  A
\* zero-copy send whose result completion already arrived still owes its
\* notification, which is recorded with the current (soon stale) generation
\* and keeps its ring entry; every other failure retires the ring entry.
A7(i) ==
  /\ V2 = "TearingDown"
  /\ V11[i] = "Issued"
  /\ V11' = [V11 EXCEPT ![i] = "Failed"]
  /\ V1'  = [V1  EXCEPT ![i] = FALSE]
  /\ V5'  = V5 - 1
  /\ IF V7[i] = "Zc" /\ V3[i] >= 1
       THEN /\ V8'  = V8 \cup {[id |-> i, gen |-> V4[i]]}
            /\ V10' = V10
       ELSE /\ V8'  = V8
            /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V3, V9, V4, V6>>

\* A late zero-copy notification finally arrives.  Its generation is stale,
\* so nothing is delivered to the current occupant of the slot; only the
\* kernel submitted counter drops.
A5(lc) ==
  /\ lc \in V8
  /\ V8'  = V8 \ {lc}
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V11, V7, V3, V9, V1, V5, V4, V6>>

\* Recycle a resolved slot: it becomes unused at a fresh generation, without
\* touching either live counter.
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
(* Next-state relation and specification                                   *)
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

\* Only the three normal completion delivery actions are fair, per id.
Spec ==
  /\ Init
  /\ [][Next]_O5
  /\ \A i \in Ids : WF_O5(A4(i))
  /\ \A i \in Ids : WF_O5(A6(i))
  /\ \A i \in Ids : WF_O5(A3(i))

(***************************************************************************)
(* Properties                                                              *)
(***************************************************************************)

\* Domains.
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

\* The registry counter is exactly the number of outstanding ids, and it
\* never exceeds the capacity bound.
O1 ==
  /\ V5 = Cardinality(O13)
  /\ V5 <= MaxInflight

\* The kernel submitted counter exceeds the registry counter by exactly the
\* number of still owed zero-copy notifications.
O10 == V10 = V5 + Cardinality(V8)

\* An owed notification never refers to a live new occupant of its slot: as
\* long as it carries the slot's current generation the slot is still the
\* failed request that owes it, and any reissue bumps the generation past it.
O6 ==
  \A lc \in V8 :
    /\ lc.gen <= V4[lc.id]
    /\ (V11[lc.id] = "Issued" => lc.gen < V4[lc.id])
    /\ (lc.gen = V4[lc.id] => V11[lc.id] = "Failed")

\* Result contract: a reply is recorded exactly when a result completion has
\* been seen, every completed request got its reply, and a failed request
\* never got one unless its zero-copy result had already arrived.
O4 ==
  \A i \in Ids :
    /\ (V9[i] <=> V3[i] >= 1)
    /\ (V11[i] = "Completed" => V9[i])
    /\ (V11[i] = "Failed" /\ V7[i] = "NonZc" => ~V9[i])
    /\ (V11[i] = "Unused" => (~V9[i] /\ V3[i] = 0))

\* Buffer lifetime: a buffer is pinned exactly while its request is live.
O11 == \A i \in Ids : V1[i] <=> (V11[i] = "Issued")

\* Zero-copy lifetime: kinds track occupancy, an ordinary operation needs one
\* completion, a zero-copy send needs two, and the buffer of a zero-copy send
\* stays pinned until its notification arrives.
O8 ==
  \A i \in Ids :
    /\ (V7[i] = "None" <=> V11[i] = "Unused")
    /\ (V7[i] = "NonZc" => V3[i] <= 1)
    /\ (V11[i] = "Issued" /\ V7[i] = "Zc" => (V1[i] /\ V3[i] <= 1))
    /\ (V11[i] = "Completed" /\ V7[i] = "Zc" => V3[i] = 2)
    /\ (V11[i] = "Completed" /\ V7[i] = "NonZc" => V3[i] = 1)

\* All safety properties together.
O12 == O15 /\ O1 /\ O10 /\ O6 /\ O4 /\ O11 /\ O8

\* Every issued request eventually completes or fails.
O3 ==
  \A i \in Ids :
    [](V11[i] = "Issued" => <>(V11[i] \in {"Completed", "Failed"}))

=============================================================================
