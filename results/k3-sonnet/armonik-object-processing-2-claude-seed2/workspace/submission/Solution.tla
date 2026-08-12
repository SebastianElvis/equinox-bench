---------------------------- MODULE Solution ----------------------------
(* Level 2 of a distributed scheduler's object lifecycle.                *)
(* Objects move Unknown -> Registered -> {Completed, Aborted}, and are   *)
(* independently targeted / untargeted by an abstract user request.     *)

EXTENDS FiniteSets

CONSTANT Object
CONSTANT IsDenumerableSet(_)

ASSUME OP2Assumptions == IsDenumerableSet(Object)

VARIABLES V1, V2

vars == <<V1, V2>>

\* ---- Allowed per-object states (level 2) ----------------------------
O5  == "O5"    \* Unknown
O6  == "O6"    \* Registered
O9  == "O9"    \* Completed
O10 == "O10"   \* Aborted

\* ---- Derived per-state object sets (level 2) -------------------------
O1  == {o \in Object : V1[o] = O5}    \* UnknownObjects
O2  == {o \in Object : V1[o] = O6}    \* RegisteredObjects
O17 == {o \in Object : V1[o] = O9}    \* CompletedObjects
O19 == {o \in Object : V1[o] = O10}   \* AbortedObjects

\* ---- Type correctness -------------------------------------------------
O18 == V1 \in [Object -> {O5, O6, O9, O10}] /\ V2 \in SUBSET Object

Init == V1 = [o \in Object |-> O5] /\ V2 = {}

A3(O) == /\ O \in (SUBSET Object) \ {{}}
         /\ \A o \in O : V1[o] = O5
         /\ V1' = [o \in Object |-> IF o \in O THEN O6 ELSE V1[o]]
         /\ UNCHANGED V2

A4(O) == /\ O \in (SUBSET Object) \ {{}}
         /\ \A o \in O : V1[o] \in {O6, O9, O10}
         /\ V2' = V2 \cup O
         /\ UNCHANGED V1

A6(O) == /\ O \in (SUBSET Object) \ {{}}
         /\ O \subseteq V2
         /\ V2' = V2 \ O
         /\ UNCHANGED V1

A2(O) == /\ O \in (SUBSET Object) \ {{}}
         /\ \A o \in O : V1[o] = O6
         /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
         /\ UNCHANGED V2

A1(O) == /\ O \in (SUBSET Object) \ {{}}
         /\ \A o \in O : V1[o] = O6
         /\ V1' = [o \in Object |-> IF o \in O THEN O10 ELSE V1[o]]
         /\ UNCHANGED V2

A5 == /\ \A o \in V2 : V1[o] \in {O9, O10}
      /\ UNCHANGED vars

Next == \/ \E O \in (SUBSET Object) \ {{}} : A3(O) \/ A4(O) \/ A6(O) \/ A2(O) \/ A1(O)
        \/ A5

\* Weakly fair singleton completion and abort, while the object is targeted.
O3 == \A o \in Object : WF_vars(A2({o}) /\ o \in V2) /\ WF_vars(A1({o}) /\ o \in V2)

Spec == Init /\ [][Next]_vars /\ O3

\* Completed and aborted states are each permanent.
O14 == \A o \in Object :
         /\ [](V1[o] = O9 => [](V1[o] = O9))
         /\ [](V1[o] = O10 => [](V1[o] = O10))

\* ---- Refinement onto the level-1 (base) specification -----------------
\* O4 is the base model's single finalized state, collapsing O9 and O10.
O4 == "O4"

\* O20 projects the current state function onto the base model's states.
O20 == [o \in Object |-> IF V1[o] \in {O9, O10} THEN O4 ELSE V1[o]]

\* O7 is the base model's derived set of finalized objects.
O7 == {o \in Object : O20[o] = O4}

\* O8 is the base model's type correctness check.
O8 == O20 \in [Object -> {O5, O6, O4}] /\ V2 \in SUBSET Object

\* O11 is the base model's initial predicate.
O11 == O20 = [o \in Object |-> O5] /\ V2 = {}

\* O12 is the base model's next-state relation, stated over the projection.
O12 ==
  \/ \E O \in (SUBSET Object) \ {{}} :
       \/ /\ \A o \in O : O20[o] = O5
          /\ O20' = [o \in Object |-> IF o \in O THEN O6 ELSE O20[o]]
          /\ V2' = V2
       \/ /\ \A o \in O : O20[o] # O5
          /\ V2' = V2 \cup O
          /\ O20' = O20
       \/ /\ O \subseteq V2
          /\ V2' = V2 \ O
          /\ O20' = O20
       \/ /\ \A o \in O : O20[o] = O6
          /\ O20' = [o \in Object |-> IF o \in O THEN O4 ELSE O20[o]]
          /\ V2' = V2
  \/ /\ \A o \in V2 : O20[o] = O4
     /\ O20' = O20 /\ V2' = V2

\* O13 is the base model's fairness: weakly fair singleton finalization
\* while the object is targeted.
O13 == \A o \in Object :
         WF_<<O20, V2>>(
           /\ o \in V2
           /\ O20[o] = O6
           /\ O20' = [oo \in Object |-> IF oo = o THEN O4 ELSE O20[oo]]
           /\ V2' = V2)

\* O15 is the exact level-1 specification, stated over the projected state.
O15 == O11 /\ [][O12]_<<O20, V2>> /\ O13

\* O16 requires the projected behavior to satisfy the level-1 specification.
O16 == Spec => O15

=============================================================================
