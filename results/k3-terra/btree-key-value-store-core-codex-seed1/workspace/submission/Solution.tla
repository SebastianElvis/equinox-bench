---------------- MODULE Solution ----------------

CONSTANTS Keys, Vals, MISSING, NIL

VARIABLES V3, V1, V4, V5, V2

vars == <<V3, V1, V4, V5, V2>>

O1(key) == V2[key] = MISSING

O2 == {"get", "insert", "delete", "update"}

O3(key) == V2[key] # MISSING

Init ==
    /\ V3 = NIL
    /\ V1 = NIL
    /\ V4 = NIL
    /\ V5 = "ready"
    /\ V2 = [key \in Keys |-> MISSING]

A3(key) ==
    /\ key \in Keys
    /\ V5 = "ready"
    /\ V3' = "get"
    /\ V1' = key
    /\ V4' = NIL
    /\ V5' = "working"
    /\ UNCHANGED V2

A4 ==
    /\ V5 = "working"
    /\ V3 = "get"
    /\ V1 \in Keys
    /\ V4' = V2[V1]
    /\ V5' = "ready"
    /\ UNCHANGED <<V3, V1, V2>>

A5(key, val) ==
    /\ key \in Keys
    /\ val \in Vals
    /\ V5 = "ready"
    /\ V3' = "insert"
    /\ V1' = <<key, val>>
    /\ V4' = NIL
    /\ V5' = "working"
    /\ UNCHANGED V2

A6 ==
    /\ V5 = "working"
    /\ V3 = "insert"
    /\ V1 \in (Keys \X Vals)
    /\ V2' = IF O1(V1[1])
              THEN [V2 EXCEPT ![V1[1]] = V1[2]]
              ELSE V2
    /\ V4' = IF O1(V1[1]) THEN "ok" ELSE "error"
    /\ V5' = "ready"
    /\ UNCHANGED <<V3, V1>>

A7(key, val) ==
    /\ key \in Keys
    /\ val \in Vals
    /\ V5 = "ready"
    /\ V3' = "update"
    /\ V1' = <<key, val>>
    /\ V4' = NIL
    /\ V5' = "working"
    /\ UNCHANGED V2

A8 ==
    /\ V5 = "working"
    /\ V3 = "update"
    /\ V1 \in (Keys \X Vals)
    /\ V2' = IF O3(V1[1])
              THEN [V2 EXCEPT ![V1[1]] = V1[2]]
              ELSE V2
    /\ V4' = IF O3(V1[1]) THEN "ok" ELSE "error"
    /\ V5' = "ready"
    /\ UNCHANGED <<V3, V1>>

A1(key) ==
    /\ key \in Keys
    /\ V5 = "ready"
    /\ V3' = "delete"
    /\ V1' = key
    /\ V4' = NIL
    /\ V5' = "working"
    /\ UNCHANGED V2

A2 ==
    /\ V5 = "working"
    /\ V3 = "delete"
    /\ V1 \in Keys
    /\ V2' = [V2 EXCEPT ![V1] = MISSING]
    /\ V4' = "ok"
    /\ V5' = "ready"
    /\ UNCHANGED <<V3, V1>>

Next ==
    \/ \E key \in Keys : A3(key)
    \/ A4
    \/ \E key \in Keys, val \in Vals : A5(key, val)
    \/ A6
    \/ \E key \in Keys, val \in Vals : A7(key, val)
    \/ A8
    \/ \E key \in Keys : A1(key)
    \/ A2

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ WF_V3(\E key \in Keys : A1(key))

O4 ==
    /\ V1 \in (Keys \cup (Keys \X Vals) \cup {NIL})
    /\ V2 \in [Keys -> (Vals \cup {MISSING})]
    /\ V3 \in (O2 \cup {NIL})
    /\ V4 \in (Vals \cup {"ok", "error", MISSING, NIL})
    /\ V5 \in {"ready", "working"}

=================================================
