---------------------------- MODULE Solution ----------------------------
(* Abstract single-operation key-value store with request/response steps. *)
EXTENDS Naturals

CONSTANTS Keys, Vals, MISSING, NIL

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

O2 == {"get", "insert", "delete", "update"}

\* O1(key): key currently has no mapping in the store.
O1(key) == V2[key] = MISSING

\* O3(key): key currently has a mapping in the store.
O3(key) == V2[key] # MISSING

O4 ==
  /\ V1 \in Keys \cup (Keys \X Vals) \cup {NIL}
  /\ V2 \in [Keys -> Vals \cup {MISSING}]
  /\ V3 \in O2 \cup {NIL}
  /\ V4 \in Vals \cup {"ok", "error", MISSING, NIL}
  /\ V5 \in {"ready", "working"}

Init ==
  /\ V2 = [k \in Keys |-> MISSING]
  /\ V3 = NIL
  /\ V1 = NIL
  /\ V4 = NIL
  /\ V5 = "ready"

\* Get: request records the key, clears the result, and starts working.
A3(key) ==
  /\ V5 = "ready"
  /\ V3' = "get"
  /\ V1' = key
  /\ V4' = NIL
  /\ V5' = "working"
  /\ UNCHANGED V2

\* Get: response returns the current value, or MISSING, and becomes ready.
A4 ==
  /\ V5 = "working"
  /\ V3 = "get"
  /\ V4' = V2[V1]
  /\ V5' = "ready"
  /\ UNCHANGED <<V1, V2, V3>>

\* Insert: request records the key/value pair, clears the result, and starts working.
A5(key, val) ==
  /\ V5 = "ready"
  /\ V3' = "insert"
  /\ V1' = <<key, val>>
  /\ V4' = NIL
  /\ V5' = "working"
  /\ UNCHANGED V2

\* Insert: response inserts iff the key was absent, else leaves the map unchanged.
A6 ==
  /\ V5 = "working"
  /\ V3 = "insert"
  /\ IF O1(V1[1])
       THEN /\ V2' = [V2 EXCEPT ![V1[1]] = V1[2]]
            /\ V4' = "ok"
       ELSE /\ V2' = V2
            /\ V4' = "error"
  /\ V5' = "ready"
  /\ UNCHANGED <<V1, V3>>

\* Update: request records the key/value pair, clears the result, and starts working.
A7(key, val) ==
  /\ V5 = "ready"
  /\ V3' = "update"
  /\ V1' = <<key, val>>
  /\ V4' = NIL
  /\ V5' = "working"
  /\ UNCHANGED V2

\* Update: response updates iff the key was present, else leaves the map unchanged.
A8 ==
  /\ V5 = "working"
  /\ V3 = "update"
  /\ IF O3(V1[1])
       THEN /\ V2' = [V2 EXCEPT ![V1[1]] = V1[2]]
            /\ V4' = "ok"
       ELSE /\ V2' = V2
            /\ V4' = "error"
  /\ V5' = "ready"
  /\ UNCHANGED <<V1, V3>>

\* Delete: request records the key, clears the result, and starts working.
A1(key) ==
  /\ V5 = "ready"
  /\ V3' = "delete"
  /\ V1' = key
  /\ V4' = NIL
  /\ V5' = "working"
  /\ UNCHANGED V2

\* Delete: response always succeeds and makes the key missing.
A2 ==
  /\ V5 = "working"
  /\ V3 = "delete"
  /\ V2' = [V2 EXCEPT ![V1] = MISSING]
  /\ V4' = "ok"
  /\ V5' = "ready"
  /\ UNCHANGED <<V1, V3>>

Next ==
  \/ \E key \in Keys : A3(key) \/ A1(key)
  \/ \E key \in Keys, val \in Vals : A5(key, val) \/ A7(key, val)
  \/ A2 \/ A4 \/ A6 \/ A8

Spec == Init /\ [][Next]_vars /\ WF_V3(\E key \in Keys : A1(key))

=============================================================================
