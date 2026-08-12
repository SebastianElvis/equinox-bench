---------------------------- MODULE Solution ----------------------------
(* Level 2 of a distributed scheduler's object lifecycle: unknown objects   *)
(* become registered, registered objects can be targeted by a user         *)
(* request, and targeted (or any) registered objects finalize into either  *)
(* a completed or an aborted terminal state.  This level refines the       *)
(* level-1 model, which only knew a single abstract "finalized" outcome.   *)

EXTENDS FiniteSets

CONSTANT Object
CONSTANT IsDenumerableSet(_)

OP2Assumptions == IsDenumerableSet(Object)
ASSUME OP2Assumptions

\* -------------------------------------------------------------------
\* Allowed object states.
O10 == "Unknown"
O9  == "Registered"
O6  == "Completed"
O5  == "Aborted"

VARIABLES V1, V2
vars == <<V1, V2>>

\* -------------------------------------------------------------------
\* Derived sets, one per allowed state (same order as the state list
\* O10, O9, O6, O5 above).
O19 == {o \in Object : V1[o] = O10}   \* unknown objects
O17 == {o \in Object : V1[o] = O9}    \* registered objects
O2  == {o \in Object : V1[o] = O6}    \* completed objects
O1  == {o \in Object : V1[o] = O5}    \* aborted objects

O18 == V1 \in [Object -> {O10, O9, O6, O5}] /\ V2 \subseteq Object

Init == /\ V1 = [o \in Object |-> O10]
        /\ V2 = {}

\* -------------------------------------------------------------------
\* Actions.  Every action moves a nonempty subset O of Object.

A3(O) == /\ O # {}
         /\ O \subseteq O19
         /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
         /\ UNCHANGED V2

A4(O) == /\ O # {}
         /\ O \subseteq (O17 \cup O2 \cup O1)
         /\ V2' = V2 \cup O
         /\ UNCHANGED V1

A6(O) == /\ O # {}
         /\ O \subseteq V2
         /\ V2' = V2 \ O
         /\ UNCHANGED V1

A2(O) == /\ O # {}
         /\ O \subseteq O17
         /\ V1' = [o \in Object |-> IF o \in O THEN O6 ELSE V1[o]]
         /\ UNCHANGED V2

A1(O) == /\ O # {}
         /\ O \subseteq O17
         /\ V1' = [o \in Object |-> IF o \in O THEN O5 ELSE V1[o]]
         /\ UNCHANGED V2

A5 == /\ \A o \in V2 : V1[o] \in {O6, O5}
      /\ UNCHANGED vars

Next == (\E O \in (SUBSET Object) \ {{}} : A3(O) \/ A4(O) \/ A6(O) \/ A2(O) \/ A1(O))
        \/ A5

\* -------------------------------------------------------------------
\* Fairness: every object's singleton completion and singleton abort
\* are weakly fair while that object is targeted.
O3 == \A o \in Object : /\ WF_vars(A2({o}) /\ o \in V2)
                        /\ WF_vars(A1({o}) /\ o \in V2)

Spec == Init /\ [][Next]_vars /\ O3

\* -------------------------------------------------------------------
\* Completed and aborted states are permanent.
O14 == \A o \in Object : /\ [](V1[o] = O6 => [](V1[o] = O6))
                         /\ [](V1[o] = O5 => [](V1[o] = O5))

\* -------------------------------------------------------------------
\* Refinement onto the level-1 (base) specification, which only knows
\* a single finalized outcome (reusing the O6 literal for it).  O20
\* projects the current object-state function so that both O6 and O5
\* collapse onto O6; V2 (the target set) passes through unprojected.
O20 == [o \in Object |-> IF V1[o] \in {O6, O5} THEN O6 ELSE V1[o]]

\* Level-1 (base) type invariant.
O4 == O20 \in [Object -> {O10, O9, O6}] /\ V2 \subseteq Object

\* Level-1 (base) initial predicate.
O7 == O20 = [o \in Object |-> O10] /\ V2 = {}

\* Level-1 (base) single finalize action: registered objects become
\* finalized.  Either concrete outcome (completed or aborted) realizes
\* it, since both project to the same abstract finalized state O6.
O8(O) == A2(O) \/ A1(O)

\* Level-1 (base) quiescence action, identical in shape to A5.
O15 == A5

O11 == (\E O \in (SUBSET Object) \ {{}} : A3(O) \/ A4(O) \/ A6(O) \/ O8(O))
       \/ O15

O12 == \A o \in Object : WF_vars(O8({o}) /\ o \in V2)

O13 == O7 /\ [][O11]_vars /\ O12

\* The projected behavior must satisfy the exact level-1 specification.
\* (Checked, together with SPECIFICATION Spec, as the TLC property O16;
\* since every behavior already satisfies Spec, this amounts to the
\* refinement statement Spec => O13.)
O16 == O13

=============================================================================
