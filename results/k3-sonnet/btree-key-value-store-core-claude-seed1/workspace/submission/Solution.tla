---------------------------- MODULE Solution ----------------------------
(* Abstract single-operation key-value store.                            *)

CONSTANTS Keys, Vals, MISSING, NIL

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

\* The set of supported operation names.
O2 == {"get", "insert", "delete", "update"}

\* O1(key): the key currently holds a value (is present in the store).
O1(key) == V2[key] # MISSING

\* O3(key): the key currently has no mapping (is absent from the store).
O3(key) == V2[key] = MISSING

\* Exact domain of every variable: arguments, dictionary, operation,
\* result, and control state.
O4 ==
  /\ V1 \in (Keys \cup (Keys \X Vals) \cup {NIL})
  /\ V2 \in [Keys -> (Vals \cup {MISSING})]
  /\ V3 \in (O2 \cup {NIL})
  /\ V4 \in (Vals \cup {"ok", "error", MISSING, NIL})
  /\ V5 \in {"ready", "working"}

Init ==
  /\ V2 = [k \in Keys |-> MISSING]
  /\ V3 = NIL
  /\ V1 = NIL
  /\ V4 = NIL
  /\ V5 = "ready"

\* -- get --------------------------------------------------------------

A3(key) ==
  /\ key \in Keys
  /\ V5 = "ready"
  /\ V3' = "get"
  /\ V1' = key
  /\ V4' = NIL
  /\ V5' = "working"
  /\ V2' = V2

A4 ==
  /\ V5 = "working"
  /\ V3 = "get"
  /\ V4' = V2[V1]
  /\ V5' = "ready"
  /\ V3' = NIL
  /\ V1' = NIL
  /\ V2' = V2

\* -- insert -------------------------------------------------------------

A5(key, val) ==
  /\ key \in Keys
  /\ val \in Vals
  /\ V5 = "ready"
  /\ V3' = "insert"
  /\ V1' = <<key, val>>
  /\ V4' = NIL
  /\ V5' = "working"
  /\ V2' = V2

A6 ==
  /\ V5 = "working"
  /\ V3 = "insert"
  /\ IF O3(V1[1])
     THEN /\ V2' = [V2 EXCEPT ![V1[1]] = V1[2]]
          /\ V4' = "ok"
     ELSE /\ V2' = V2
          /\ V4' = "error"
  /\ V5' = "ready"
  /\ V3' = NIL
  /\ V1' = NIL

\* -- update ---------------------------------------------------------------

A7(key, val) ==
  /\ key \in Keys
  /\ val \in Vals
  /\ V5 = "ready"
  /\ V3' = "update"
  /\ V1' = <<key, val>>
  /\ V4' = NIL
  /\ V5' = "working"
  /\ V2' = V2

A8 ==
  /\ V5 = "working"
  /\ V3 = "update"
  /\ IF O1(V1[1])
     THEN /\ V2' = [V2 EXCEPT ![V1[1]] = V1[2]]
          /\ V4' = "ok"
     ELSE /\ V2' = V2
          /\ V4' = "error"
  /\ V5' = "ready"
  /\ V3' = NIL
  /\ V1' = NIL

\* -- delete -------------------------------------------------------------

A1(key) ==
  /\ key \in Keys
  /\ V5 = "ready"
  /\ V3' = "delete"
  /\ V1' = key
  /\ V4' = NIL
  /\ V5' = "working"
  /\ V2' = V2

A2 ==
  /\ V5 = "working"
  /\ V3 = "delete"
  /\ V2' = [V2 EXCEPT ![V1] = MISSING]
  /\ V4' = "ok"
  /\ V5' = "ready"
  /\ V3' = NIL
  /\ V1' = NIL

Next ==
  \/ \E key \in Keys : A3(key)
  \/ A4
  \/ \E key \in Keys, val \in Vals : A5(key, val)
  \/ A6
  \/ \E key \in Keys, val \in Vals : A7(key, val)
  \/ A8
  \/ \E key \in Keys : A1(key)
  \/ A2

Spec == Init /\ [][Next]_vars /\ WF_vars(\E key \in Keys : A1(key))

=============================================================================
