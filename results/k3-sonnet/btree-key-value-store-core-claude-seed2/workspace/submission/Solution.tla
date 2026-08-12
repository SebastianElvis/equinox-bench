---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* An abstract single-operation key-value store.  A single client issues  *)
(* one request at a time (get, insert, update, delete); every request is  *)
(* immediately followed by its matching response before another request  *)
(* may be issued.                                                         *)
(***************************************************************************)

EXTENDS FiniteSets

CONSTANTS Keys, Vals, MISSING, NIL

ASSUME IsFiniteSet(Keys) /\ IsFiniteSet(Vals)
ASSUME MISSING \notin Vals /\ NIL \notin Vals /\ MISSING # NIL

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

\* The set of operation names.
O2 == {"get", "insert", "delete", "update"}

\* True when key currently has no mapping in the store.
O1(key) == V2[key] = MISSING

\* True when key currently has a mapping in the store.
O3(key) == V2[key] # MISSING

\* Type correctness: exact domains of arguments, dictionary, operation,
\* result, and control state.
O4 == /\ V1 \in (Keys \cup (Keys \X Vals) \cup {NIL})
      /\ V2 \in [Keys -> (Vals \cup {MISSING})]
      /\ V3 \in (O2 \cup {NIL})
      /\ V4 \in (Vals \cup {"ok", "error", MISSING, NIL})
      /\ V5 \in {"ready", "working"}

Init == /\ V1 = NIL
        /\ V2 = [k \in Keys |-> MISSING]
        /\ V3 = NIL
        /\ V4 = NIL
        /\ V5 = "ready"

\* -- Get -------------------------------------------------------------

A3(key) == /\ V5 = "ready"
           /\ V3' = "get"
           /\ V1' = key
           /\ V4' = NIL
           /\ V5' = "working"
           /\ UNCHANGED V2

A4 == /\ V5 = "working"
      /\ V3 = "get"
      /\ V4' = V2[V1]
      /\ V5' = "ready"
      /\ UNCHANGED <<V1, V2, V3>>

\* -- Insert ------------------------------------------------------------

A5(key, val) == /\ V5 = "ready"
                /\ V3' = "insert"
                /\ V1' = <<key, val>>
                /\ V4' = NIL
                /\ V5' = "working"
                /\ UNCHANGED V2

A6 == /\ V5 = "working"
      /\ V3 = "insert"
      /\ LET key == V1[1]
             val == V1[2]
         IN IF O1(key)
            THEN /\ V2' = [V2 EXCEPT ![key] = val]
                 /\ V4' = "ok"
            ELSE /\ V4' = "error"
                 /\ UNCHANGED V2
      /\ V5' = "ready"
      /\ UNCHANGED <<V1, V3>>

\* -- Update --------------------------------------------------------------

A7(key, val) == /\ V5 = "ready"
                /\ V3' = "update"
                /\ V1' = <<key, val>>
                /\ V4' = NIL
                /\ V5' = "working"
                /\ UNCHANGED V2

A8 == /\ V5 = "working"
      /\ V3 = "update"
      /\ LET key == V1[1]
             val == V1[2]
         IN IF O3(key)
            THEN /\ V2' = [V2 EXCEPT ![key] = val]
                 /\ V4' = "ok"
            ELSE /\ V4' = "error"
                 /\ UNCHANGED V2
      /\ V5' = "ready"
      /\ UNCHANGED <<V1, V3>>

\* -- Delete ----------------------------------------------------------

A1(key) == /\ V5 = "ready"
           /\ V3' = "delete"
           /\ V1' = key
           /\ V4' = NIL
           /\ V5' = "working"
           /\ UNCHANGED V2

A2 == /\ V5 = "working"
      /\ V3 = "delete"
      /\ V2' = [V2 EXCEPT ![V1] = MISSING]
      /\ V4' = "ok"
      /\ V5' = "ready"
      /\ UNCHANGED <<V1, V3>>

Next == \/ \E key \in Keys : A1(key)
        \/ A2
        \/ \E key \in Keys : A3(key)
        \/ A4
        \/ \E key \in Keys, val \in Vals : A5(key, val)
        \/ A6
        \/ \E key \in Keys, val \in Vals : A7(key, val)
        \/ A8

Spec == Init /\ [][Next]_vars /\ WF_vars(\E key \in Keys : A1(key))

=============================================================================
