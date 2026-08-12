---------------------------- MODULE Solution ----------------------------
(* Level 3 of a distributed scheduler's object lifecycle: level 2 plus   *)
(* purge (data reclamation that keeps metadata) and delete (metadata     *)
(* removal) behavior.                                                    *)
EXTENDS Naturals, FiniteSets

CONSTANT Object
CONSTANT IsDenumerableSet(_)

OP3Assumptions == IsDenumerableSet(Object)
ASSUME OP3Assumptions

VARIABLES V2, V3, V1

vars == <<V2, V3, V1>>

-----------------------------------------------------------------------------
(* Allowed object states. *)

O13 == "Unknown"
O12 == "Registered"
O9  == "Completed"
O8  == "Aborted"
O11 == "Purged"

States == {O13, O12, O9, O8, O11}

(* Derived, per-state object sets. *)
O24 == {o \in Object : V2[o] = O13}   \* unknown objects
O21 == {o \in Object : V2[o] = O12}   \* registered objects
O2  == {o \in Object : V2[o] = O9}    \* completed objects
O1  == {o \in Object : V2[o] = O8}    \* aborted objects
O19 == {o \in Object : V2[o] = O11}   \* purged objects

-----------------------------------------------------------------------------
(* Type correctness. *)

O23 == /\ V2 \in [Object -> States]
       /\ V3 \subseteq Object
       /\ V1 \subseteq Object

-----------------------------------------------------------------------------
(* Initial state: every object unknown, no targets, nothing deleted. *)

Init == /\ V2 = [o \in Object |-> O13]
        /\ V3 = {}
        /\ V1 = {}

-----------------------------------------------------------------------------
(* Transitions. *)

\* Register: unknown objects become registered.
A5(O) == /\ O # {} /\ O \subseteq Object
         /\ \A o \in O : V2[o] = O13
         /\ V2' = [o \in Object |-> IF o \in O THEN O12 ELSE V2[o]]
         /\ UNCHANGED <<V3, V1>>

\* Target: nondeleted registered, completed, or aborted objects are added
\* to the target set.
A6(O) == /\ O # {} /\ O \subseteq Object
         /\ \A o \in O : /\ o \notin V1
                         /\ V2[o] \in {O12, O9, O8}
         /\ V3' = V3 \cup O
         /\ UNCHANGED <<V2, V1>>

\* Untarget: nondeleted current targets are removed from the target set.
A8(O) == /\ O # {} /\ O \subseteq Object
         /\ \A o \in O : /\ o \in V3
                         /\ o \notin V1
         /\ V3' = V3 \ O
         /\ UNCHANGED <<V2, V1>>

\* Complete: nondeleted registered objects get their (data-bearing)
\* completed outcome.
A2(O) == /\ O # {} /\ O \subseteq Object
         /\ \A o \in O : /\ o \notin V1
                         /\ V2[o] = O12
         /\ V2' = [o \in Object |-> IF o \in O THEN O9 ELSE V2[o]]
         /\ UNCHANGED <<V3, V1>>

\* Abort: nondeleted registered objects get their (no-data) aborted outcome.
A1(O) == /\ O # {} /\ O \subseteq Object
         /\ \A o \in O : /\ o \notin V1
                         /\ V2[o] = O12
         /\ V2' = [o \in Object |-> IF o \in O THEN O8 ELSE V2[o]]
         /\ UNCHANGED <<V3, V1>>

\* Purge: completed objects free their data while keeping metadata.
A4(O) == /\ O # {} /\ O \subseteq Object
         /\ \A o \in O : V2[o] = O9
         /\ V2' = [o \in Object |-> IF o \in O THEN O11 ELSE V2[o]]
         /\ UNCHANGED <<V3, V1>>

\* Delete: registered, aborted, or purged objects lose their metadata.
\* A registered object that is currently targeted is rejected.
A3(O) == /\ O # {} /\ O \subseteq Object
         /\ \A o \in O : /\ V2[o] \in {O12, O8, O11}
                         /\ ~ (V2[o] = O12 /\ o \in V3)
         /\ V1' = V1 \cup O
         /\ UNCHANGED <<V2, V3>>

\* Unchanged from level 2: enabled once every target has reached a
\* completed, aborted, or purged outcome; clears the nondeleted targets
\* (deleted objects keep their frozen target membership, per O4).
A7 == /\ \A o \in V3 : V2[o] \in {O9, O8, O11}
      /\ V3' = V3 \cap V1
      /\ UNCHANGED <<V2, V1>>

Next == \/ \E O \in (SUBSET Object) \ {{}} :
              \/ A5(O) \/ A6(O) \/ A8(O)
              \/ A2(O) \/ A1(O)
              \/ A4(O) \/ A3(O)
        \/ A7

-----------------------------------------------------------------------------
(* Fairness: while an object is targeted, singleton completion and
   singleton abort are weakly fair. Purge and delete get no fairness. *)

O6 == \A o \in Object : /\ WF_vars(A2({o}) /\ o \in V3)
                          /\ WF_vars(A1({o}) /\ o \in V3)

Spec == Init /\ [][Next]_vars /\ O6

-----------------------------------------------------------------------------
(* Properties. *)

\* A deleted object is not unknown.
O5 == V1 \cap O24 = {}

\* A targeted registered object is never deleted.
O22 == \A o \in Object : (V2[o] = O12 /\ o \in V3) => o \notin V1

\* Deletion happens only from registered, aborted, or purged states;
\* completed objects are excluded.
O3 == V1 \subseteq (O21 \cup O1 \cup O19)

\* Completion is permanent up to purging: once completed, an object stays
\* completed or purged forever.
O17 == \A o \in Object : [](V2[o] = O9 => [](V2[o] \in {O9, O11}))

\* Abort is permanent.
O18 == \A o \in Object : [](V2[o] = O8 => [](V2[o] = O8))

\* A deleted object's lifecycle state and target membership never change.
O4 == [][\A o \in V1 : /\ V2'[o] = V2[o]
                        /\ (o \in V3') = (o \in V3)]_vars

-----------------------------------------------------------------------------
(* Refinement to the exact level-2 specification: project purged objects
   to completed and leave every other state unchanged. *)

O25 == [o \in Object |-> IF V2[o] = O11 THEN O9 ELSE V2[o]]

L2 == INSTANCE Level2 WITH V2 <- O25, V3 <- V3

O20 == L2!Spec

=============================================================================
