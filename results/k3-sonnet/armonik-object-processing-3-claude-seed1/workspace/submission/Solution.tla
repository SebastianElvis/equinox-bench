---------------------------- MODULE Solution ----------------------------
(* Level 3 of a distributed scheduler's object lifecycle: adds purge and   *)
(* delete behavior on top of the level-2 register/target/complete/abort    *)
(* lifecycle.                                                              *)

EXTENDS Naturals, FiniteSets

CONSTANT Object
CONSTANT IsDenumerableSet(_)

OP3Assumptions == IsDenumerableSet(Object)

ASSUME OP3Assumptions

\* -------------------------------------------------------------------
\* Allowed object lifecycle states.
\* -------------------------------------------------------------------
O13 == "Unknown"
O12 == "Registered"
O9  == "Completed"
O8  == "Aborted"
O11 == "Purged"

States == {O13, O12, O9, O8, O11}

VARIABLES V2, V3, V1

vars == <<V2, V3, V1>>

\* -------------------------------------------------------------------
\* Derived per-state object sets.
\* -------------------------------------------------------------------
O24 == {o \in Object : V2[o] = O13}   \* unknown objects
O21 == {o \in Object : V2[o] = O12}   \* registered objects
O2  == {o \in Object : V2[o] = O9}    \* completed objects
O1  == {o \in Object : V2[o] = O8}    \* aborted objects
O19 == {o \in Object : V2[o] = O11}   \* purged objects

\* -------------------------------------------------------------------
\* Type correctness.
\* -------------------------------------------------------------------
O23 ==
  /\ V2 \in [Object -> States]
  /\ V3 \subseteq Object
  /\ V1 \subseteq Object

Init ==
  /\ V2 = [o \in Object |-> O13]
  /\ V3 = {}
  /\ V1 = {}

\* -------------------------------------------------------------------
\* Transitions.
\* -------------------------------------------------------------------

\* A5(O): unknown objects in O become registered.
A5(O) ==
  /\ O \subseteq Object /\ O # {}
  /\ \A o \in O : V2[o] = O13
  /\ V2' = [o2 \in Object |-> IF o2 \in O THEN O12 ELSE V2[o2]]
  /\ V3' = V3
  /\ V1' = V1

\* A6(O): nondeleted registered/completed/aborted objects join the target set.
A6(O) ==
  /\ O \subseteq Object /\ O # {}
  /\ \A o \in O : V2[o] \in {O12, O9, O8} /\ o \notin V1
  /\ V3' = V3 \cup O
  /\ V2' = V2
  /\ V1' = V1

\* A8(O): nondeleted current targets leave the target set.
A8(O) ==
  /\ O \subseteq Object /\ O # {}
  /\ \A o \in O : o \in V3 /\ o \notin V1
  /\ V3' = V3 \ O
  /\ V2' = V2
  /\ V1' = V1

\* A2(O): nondeleted registered objects complete.
A2(O) ==
  /\ O \subseteq Object /\ O # {}
  /\ \A o \in O : V2[o] = O12 /\ o \notin V1
  /\ V2' = [o2 \in Object |-> IF o2 \in O THEN O9 ELSE V2[o2]]
  /\ V3' = V3
  /\ V1' = V1

\* A1(O): nondeleted registered objects abort.
A1(O) ==
  /\ O \subseteq Object /\ O # {}
  /\ \A o \in O : V2[o] = O12 /\ o \notin V1
  /\ V2' = [o2 \in Object |-> IF o2 \in O THEN O8 ELSE V2[o2]]
  /\ V3' = V3
  /\ V1' = V1

\* A4(O): completed objects are purged (data freed, metadata kept).
A4(O) ==
  /\ O \subseteq Object /\ O # {}
  /\ \A o \in O : V2[o] = O9
  /\ V2' = [o2 \in Object |-> IF o2 \in O THEN O11 ELSE V2[o2]]
  /\ V3' = V3
  /\ V1' = V1

\* A3(O): registered/aborted/purged objects are deleted (metadata removed);
\* a targeted registered object is protected from deletion.
A3(O) ==
  /\ O \subseteq Object /\ O # {}
  /\ \A o \in O : V2[o] \in {O12, O8, O11} /\ ~(V2[o] = O12 /\ o \in V3)
  /\ V1' = V1 \cup O
  /\ V2' = V2
  /\ V3' = V3

\* A7: enabled when every target has reached a terminal (or purged) outcome.
A7 ==
  /\ \A o \in V3 : V2[o] \in {O9, O8, O11}
  /\ UNCHANGED vars

Next ==
  \/ \E O \in (SUBSET Object) \ {{}} :
       A5(O) \/ A6(O) \/ A8(O) \/ A2(O) \/ A1(O) \/ A4(O) \/ A3(O)
  \/ A7

\* -------------------------------------------------------------------
\* Fairness: weakly fair singleton completion/abort while targeted.
\* Purge and delete get no fairness.
\* -------------------------------------------------------------------
O6 ==
  \A o \in Object :
    /\ WF_vars(A2({o}) /\ o \in V3)
    /\ WF_vars(A1({o}) /\ o \in V3)

Spec == Init /\ [][Next]_vars /\ O6

\* -------------------------------------------------------------------
\* Properties.
\* -------------------------------------------------------------------

\* O5: a deleted object is never unknown.
O5 == \A o \in V1 : V2[o] # O13

\* O22: a targeted registered object is never deleted.
O22 == \A o \in Object : (V2[o] = O12 /\ o \in V3) => o \notin V1

\* O3: deletion is possible only from registered/aborted/purged; completed
\* objects are excluded.
O3 == \A o \in V1 : V2[o] \in {O12, O8, O11}

\* O17: completed is permanent (may only additionally become purged).
O17 == \A o \in Object : [](V2[o] = O9 => [](V2[o] \in {O9, O11}))

\* O18: aborted is permanent.
O18 == \A o \in Object : [](V2[o] = O8 => [](V2[o] = O8))

\* O4: a deleted object's lifecycle state and target membership never change.
O4 ==
  [][ \A o \in Object :
        (o \in V1) => (V2'[o] = V2[o] /\ ((o \in V3') <=> (o \in V3))) ]_vars

\* -------------------------------------------------------------------
\* O25: project purged objects to completed, leaving all other states
\* unchanged, and O20: the projected behavior must satisfy the exact
\* level-2 specification (register / target / untarget / complete / abort,
\* no purge, no delete).
\* -------------------------------------------------------------------
O25 == [o \in Object |-> IF V2[o] = O11 THEN O9 ELSE V2[o]]

L2_vars == <<O25, V3>>

L2_Init == O25 = [o \in Object |-> O13] /\ V3 = {}

L2_A5(O) ==
  /\ O \subseteq Object /\ O # {}
  /\ \A o \in O : O25[o] = O13
  /\ O25' = [o2 \in Object |-> IF o2 \in O THEN O12 ELSE O25[o2]]
  /\ V3' = V3

L2_A6(O) ==
  /\ O \subseteq Object /\ O # {}
  /\ \A o \in O : O25[o] \in {O12, O9, O8}
  /\ V3' = V3 \cup O
  /\ O25' = O25

L2_A8(O) ==
  /\ O \subseteq Object /\ O # {}
  /\ \A o \in O : o \in V3
  /\ V3' = V3 \ O
  /\ O25' = O25

L2_A2(O) ==
  /\ O \subseteq Object /\ O # {}
  /\ \A o \in O : O25[o] = O12
  /\ O25' = [o2 \in Object |-> IF o2 \in O THEN O9 ELSE O25[o2]]
  /\ V3' = V3

L2_A1(O) ==
  /\ O \subseteq Object /\ O # {}
  /\ \A o \in O : O25[o] = O12
  /\ O25' = [o2 \in Object |-> IF o2 \in O THEN O8 ELSE O25[o2]]
  /\ V3' = V3

L2_A7 ==
  /\ \A o \in V3 : O25[o] \in {O9, O8}
  /\ UNCHANGED L2_vars

L2_Next ==
  \/ \E O \in (SUBSET Object) \ {{}} :
       L2_A5(O) \/ L2_A6(O) \/ L2_A8(O) \/ L2_A2(O) \/ L2_A1(O)
  \/ L2_A7

L2_Fairness ==
  \A o \in Object :
    /\ WF_L2_vars(L2_A2({o}) /\ o \in V3)
    /\ WF_L2_vars(L2_A1({o}) /\ o \in V3)

O20 == L2_Init /\ [][L2_Next]_L2_vars /\ L2_Fairness

=============================================================================
