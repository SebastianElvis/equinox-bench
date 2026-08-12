------------------------------ MODULE Solution ------------------------------
EXTENDS FiniteSets

CONSTANTS Keys, Vals, MISSING, NIL

VARIABLES V3, V1, V4, V5, V2

O2 == {"get", "insert", "delete", "update"}

ASSUME /\ IsFiniteSet(Keys)
       /\ IsFiniteSet(Vals)
       /\ MISSING # NIL
       /\ MISSING \notin Vals \union O2
       /\ NIL \notin Vals \union O2

O1(key) == V2[key] = MISSING

O3(key) == V2[key] # MISSING

Init ==
    /\ V3 = NIL
    /\ V1 = NIL
    /\ V4 = NIL
    /\ V5 = "ready"
    /\ V2 = [key \in Keys |-> MISSING]

A3(key) ==
    /\ V5 = "ready"
    /\ key \in Keys
    /\ V3' = "get"
    /\ V1' = key
    /\ V4' = NIL
    /\ V5' = "working"
    /\ UNCHANGED V2

A4 ==
    /\ V5 = "working"
    /\ V3 = "get"
    /\ V4' = V2[V1]
    /\ V5' = "ready"
    /\ UNCHANGED <<V3, V1, V2>>

A5(key, val) ==
    /\ V5 = "ready"
    /\ key \in Keys
    /\ val \in Vals
    /\ V3' = "insert"
    /\ V1' = <<key, val>>
    /\ V4' = NIL
    /\ V5' = "working"
    /\ UNCHANGED V2

A6 ==
    /\ V5 = "working"
    /\ V3 = "insert"
    /\ IF O1(V1[1])
          THEN /\ V2' = [V2 EXCEPT ![V1[1]] = V1[2]]
               /\ V4' = "ok"
          ELSE /\ UNCHANGED V2
               /\ V4' = "error"
    /\ V5' = "ready"
    /\ UNCHANGED <<V3, V1>>

A7(key, val) ==
    /\ V5 = "ready"
    /\ key \in Keys
    /\ val \in Vals
    /\ V3' = "update"
    /\ V1' = <<key, val>>
    /\ V4' = NIL
    /\ V5' = "working"
    /\ UNCHANGED V2

A8 ==
    /\ V5 = "working"
    /\ V3 = "update"
    /\ IF O3(V1[1])
          THEN /\ V2' = [V2 EXCEPT ![V1[1]] = V1[2]]
               /\ V4' = "ok"
          ELSE /\ UNCHANGED V2
               /\ V4' = "error"
    /\ V5' = "ready"
    /\ UNCHANGED <<V3, V1>>

A1(key) ==
    /\ V5 = "ready"
    /\ key \in Keys
    /\ V3' = "delete"
    /\ V1' = key
    /\ V4' = NIL
    /\ V5' = "working"
    /\ UNCHANGED V2

A2 ==
    /\ V5 = "working"
    /\ V3 = "delete"
    /\ V2' = [V2 EXCEPT ![V1] = MISSING]
    /\ V4' = "ok"
    /\ V5' = "ready"
    /\ UNCHANGED <<V3, V1>>

Next ==
    \/ \E key \in Keys : A3(key)
    \/ A4
    \/ \E key \in Keys : \E val \in Vals : A5(key, val)
    \/ A6
    \/ \E key \in Keys : \E val \in Vals : A7(key, val)
    \/ A8
    \/ \E key \in Keys : A1(key)
    \/ A2

Spec ==
    /\ Init
    /\ [][Next]_<<V3, V1, V4, V5, V2>>
    /\ WF_V3(\E key \in Keys : A1(key))

O4 ==
    /\ V3 \in O2 \union {NIL}
    /\ V1 \in Keys \union (Keys \X Vals) \union {NIL}
    /\ V4 \in Vals \union {"ok", "error", MISSING, NIL}
    /\ V5 \in {"ready", "working"}
    /\ V2 \in [Keys -> Vals \union {MISSING}]

=============================================================================
