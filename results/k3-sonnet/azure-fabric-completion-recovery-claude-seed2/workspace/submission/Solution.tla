---------------------------- MODULE Solution ----------------------------
(* Bounded completion registry, io_uring submitted counter, reusable      *)
(* request slots, zero-copy buffer lifetime, and connection teardown /    *)
(* reconnect.                                                             *)

EXTENDS Naturals, FiniteSets

CONSTANTS Ids, MaxInflight, MaxOps

VARIABLES
  V2,   \* connection state
  V11,  \* per-id request status
  V7,   \* per-id operation kind
  V3,   \* per-id completion count (0..2)
  V9,   \* per-id result-delivered flag
  V1,   \* per-id buffer-pinned flag
  V5,   \* registry live counter
  V4,   \* per-id reuse generation
  V6,   \* total issue count
  V10,  \* kernel submitted (ring) counter
  V8    \* owed zero-copy notifications: {[id |-> i, gen |-> g], ...}

vars == <<V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

ConnStates == {"Connecting", "Handshaking", "Established", "TearingDown", "Down"}
ReqStates  == {"Unused", "Issued", "Completed", "Failed"}
Kinds      == {"None", "Zc", "NonZc"}

-----------------------------------------------------------------------------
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
(* Issue *)

A9(i, k) ==
  /\ V2 = "Established"
  /\ V5 < MaxInflight
  /\ V10 < MaxInflight
  /\ V6 < MaxOps
  /\ V11[i] = "Unused"
  /\ k \in {"Zc", "NonZc"}
  /\ V11' = [V11 EXCEPT ![i] = "Issued"]
  /\ V7'  = [V7 EXCEPT ![i] = k]
  /\ V1'  = [V1 EXCEPT ![i] = TRUE]
  /\ V5'  = V5 + 1
  /\ V10' = V10 + 1
  /\ V6'  = V6 + 1
  /\ UNCHANGED <<V2, V3, V9, V4, V8>>

-----------------------------------------------------------------------------
(* Normal completion delivery *)

\* First (result) completion of a zero-copy request: reply set, still live.
A4(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i]  = "Zc"
  /\ V9[i]  = FALSE
  /\ V9' = [V9 EXCEPT ![i] = TRUE]
  /\ V3' = [V3 EXCEPT ![i] = V3[i] + 1]
  /\ UNCHANGED <<V2, V11, V7, V1, V5, V4, V6, V10, V8>>

\* Second (notification) completion of a zero-copy request: finishes it.
A6(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i]  = "Zc"
  /\ V9[i]  = TRUE
  /\ V3[i]  = 1
  /\ V11' = [V11 EXCEPT ![i] = "Completed"]
  /\ V1'  = [V1 EXCEPT ![i] = FALSE]
  /\ V3'  = [V3 EXCEPT ![i] = V3[i] + 1]
  /\ V5'  = V5 - 1
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V9, V4, V6, V8>>

\* Single completion of a non-zero-copy request: delivery + completion at once.
A3(i) ==
  /\ V11[i] = "Issued"
  /\ V7[i]  = "NonZc"
  /\ V9[i]  = FALSE
  /\ V11' = [V11 EXCEPT ![i] = "Completed"]
  /\ V9'  = [V9 EXCEPT ![i] = TRUE]
  /\ V3'  = [V3 EXCEPT ![i] = V3[i] + 1]
  /\ V1'  = [V1 EXCEPT ![i] = FALSE]
  /\ V5'  = V5 - 1
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V4, V6, V8>>

-----------------------------------------------------------------------------
(* Faults *)

\* Teardown failure of an in-flight request.
A7(i) ==
  /\ V2 = "TearingDown"
  /\ V11[i] = "Issued"
  /\ \/ /\ V7[i] = "Zc"
        /\ V9[i] = TRUE
        /\ V11' = [V11 EXCEPT ![i] = "Failed"]
        /\ V1'  = [V1 EXCEPT ![i] = FALSE]
        /\ V5'  = V5 - 1
        /\ V8'  = V8 \union {[id |-> i, gen |-> V4[i]]}
        /\ UNCHANGED V10
     \/ /\ ~(V7[i] = "Zc" /\ V9[i] = TRUE)
        /\ V11' = [V11 EXCEPT ![i] = "Failed"]
        /\ V1'  = [V1 EXCEPT ![i] = FALSE]
        /\ V5'  = V5 - 1
        /\ V10' = V10 - 1
        /\ UNCHANGED V8
  /\ UNCHANGED <<V2, V7, V3, V9, V4, V6>>

\* A late zero-copy notification for an already-failed / recycled request.
A5(lc) ==
  /\ lc \in V8
  /\ V8'  = V8 \ {lc}
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V11, V7, V3, V9, V1, V5, V4, V6>>

\* Recycle a finished slot for reuse.
A11(i) ==
  /\ V11[i] \in {"Completed", "Failed"}
  /\ V11' = [V11 EXCEPT ![i] = "Unused"]
  /\ V7'  = [V7 EXCEPT ![i] = "None"]
  /\ V3'  = [V3 EXCEPT ![i] = 0]
  /\ V9'  = [V9 EXCEPT ![i] = FALSE]
  /\ V4'  = [V4 EXCEPT ![i] = V4[i] + 1]
  /\ UNCHANGED <<V2, V1, V5, V6, V10, V8>>

-----------------------------------------------------------------------------
Next ==
  \/ A2 \/ A1 \/ A8 \/ A10
  \/ \E i \in Ids, k \in {"Zc", "NonZc"} : A9(i, k)
  \/ \E i \in Ids : A4(i)
  \/ \E i \in Ids : A6(i)
  \/ \E i \in Ids : A3(i)
  \/ \E i \in Ids : A7(i)
  \/ \E i \in Ids : A11(i)
  \/ \E lc \in V8 : A5(lc)

O5 == \A i \in Ids : WF_vars(A4(i)) /\ WF_vars(A6(i)) /\ WF_vars(A3(i))

Spec == Init /\ [][Next]_vars /\ O5

-----------------------------------------------------------------------------
(* Properties *)

\* Every issued request eventually completes or fails.
O3 == \A i \in Ids : (V11[i] = "Issued") ~> (V11[i] \in {"Completed", "Failed"})

\* Domain / type invariant.
O15 ==
  /\ V2  \in ConnStates
  /\ V11 \in [Ids -> ReqStates]
  /\ V7  \in [Ids -> Kinds]
  /\ V3  \in [Ids -> 0..2]
  /\ V9  \in [Ids -> BOOLEAN]
  /\ V1  \in [Ids -> BOOLEAN]
  /\ V4  \in [Ids -> Nat]
  /\ V5  \in Nat
  /\ V6  \in Nat
  /\ V10 \in Nat
  /\ V8  \subseteq [id: Ids, gen: Nat]

\* Registry live counter equals the number of outstanding ids, bounded.
O1 ==
  /\ V5 = Cardinality({i \in Ids : V11[i] = "Issued"})
  /\ V5 <= MaxInflight

\* The kernel submitted counter accounts for live issues plus owed
\* late notifications recorded after a zero-copy failure.
O10 ==
  V10 = Cardinality({i \in Ids : V11[i] = "Issued"}) + Cardinality(V8)

\* Stale notification records never match a live occupant's generation.
O6 == \A r \in V8 : (V11[r.id] = "Issued") => (V4[r.id] # r.gen)

\* Once a slot is recycled to Unused its reply flag is cleared.
O4 == \A i \in Ids : V11[i] = "Unused" => V9[i] = FALSE

\* The buffer stays pinned exactly while a request is live (Issued).
O11 == \A i \in Ids : V1[i] = (V11[i] = "Issued")

\* Completion-count contract tied to result/buffer lifetime.
O8 ==
  \A i \in Ids :
    /\ (V11[i] = "Unused") => V3[i] = 0
    /\ (V11[i] = "Completed" /\ V7[i] = "NonZc") => V3[i] = 1
    /\ (V11[i] = "Completed" /\ V7[i] = "Zc")    => V3[i] = 2
    /\ V3[i] <= 2

\* Issue budget and ring capacity bounds.
O12 ==
  /\ V6  <= MaxOps
  /\ V10 <= MaxInflight

=============================================================================
