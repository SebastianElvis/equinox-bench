---------------------------- MODULE Solution ----------------------------
(* Level 2 of a distributed scheduler's object lifecycle.  Objects move    *)
(* from unknown to registered, and registered objects that are targeted   *)
(* eventually complete or abort.  This level refines a base (level 1)     *)
(* model in which completion and abortion are not yet distinguished.      *)

EXTENDS Naturals, FiniteSets

CONSTANTS
    Object,
    IsDenumerableSet(_)

VARIABLES V1, V2

vars == <<V1, V2>>

\* Object is conceptually denumerable; the evaluation config substitutes
\* IsDenumerableSet with IsFiniteSet for a concrete finite instantiation.
OP2Assumptions == IsDenumerableSet(Object)

ASSUME OP2Assumptions

------------------------------------------------------------------------
\* Allowed per-object states.

O10 == "Unknown"
O9  == "Registered"
O6  == "Completed"
O5  == "Aborted"

States == {O10, O9, O6, O5}

------------------------------------------------------------------------
\* Derived sets.

O1  == {o \in Object : V1[o] = O10}            \* unknown (unregistered)
O17 == {o \in Object : V1[o] = O9}             \* registered
O2  == {o \in Object : V1[o] \in {O6, O5}}     \* finalized: completed or aborted
O19 == V2 \ O2                                  \* targeted but not yet finalized

------------------------------------------------------------------------
\* Type correctness.

O18 == /\ V1 \in [Object -> States]
        /\ V2 \subseteq Object

------------------------------------------------------------------------
\* Initial state: every object unknown, nothing targeted.

Init == /\ V1 = [o \in Object |-> O10]
         /\ V2 = {}

------------------------------------------------------------------------
\* Transitions.  Each action atomically updates a nonempty set of objects.

A3(O) == /\ O # {}
          /\ O \subseteq Object
          /\ \A o \in O : V1[o] = O10
          /\ V1' = [x \in Object |-> IF x \in O THEN O9 ELSE V1[x]]
          /\ UNCHANGED V2

A4(O) == /\ O # {}
          /\ O \subseteq Object
          /\ \A o \in O : V1[o] \in {O9, O6, O5}
          /\ V2' = V2 \cup O
          /\ UNCHANGED V1

A6(O) == /\ O # {}
          /\ O \subseteq V2
          /\ V2' = V2 \ O
          /\ UNCHANGED V1

A2(O) == /\ O # {}
          /\ O \subseteq Object
          /\ \A o \in O : V1[o] = O9
          /\ V1' = [x \in Object |-> IF x \in O THEN O6 ELSE V1[x]]
          /\ UNCHANGED V2

A1(O) == /\ O # {}
          /\ O \subseteq Object
          /\ \A o \in O : V1[o] = O9
          /\ V1' = [x \in Object |-> IF x \in O THEN O5 ELSE V1[x]]
          /\ UNCHANGED V2

A5 == /\ O19 = {}
       /\ UNCHANGED vars

Next == (\E O \in (SUBSET Object) \ {{}} : A3(O) \/ A4(O) \/ A6(O) \/ A2(O) \/ A1(O))
         \/ A5

------------------------------------------------------------------------
\* Fairness: while an object is targeted, both singleton completion and
\* singleton abortion are weakly fair.

O3 == \A o \in Object : /\ WF_vars(A2({o}) /\ o \in V2)
                          /\ WF_vars(A1({o}) /\ o \in V2)

Spec == Init /\ [][Next]_vars /\ O3

------------------------------------------------------------------------
\* Properties.

\* Completed and aborted states are each permanent: once reached, an
\* object never leaves that state.
O14 == \A o \in Object : /\ [](V1[o] = O6 => [](V1[o] = O6))
                           /\ [](V1[o] = O5 => [](V1[o] = O5))

\* O20 projects both completed and aborted onto the base model's single
\* finalized state, leaving unknown/registered and the target set as is.
BaseFinalized == "Finalized"

O20 == [o \in Object |-> IF o \in O2 THEN BaseFinalized ELSE V1[o]]

L_A3(O) == /\ O # {}
            /\ O \subseteq Object
            /\ \A o \in O : O20[o] = O10
            /\ O20' = [x \in Object |-> IF x \in O THEN O9 ELSE O20[x]]
            /\ UNCHANGED V2

L_A4(O) == /\ O # {}
            /\ O \subseteq Object
            /\ \A o \in O : O20[o] \in {O9, BaseFinalized}
            /\ V2' = V2 \cup O
            /\ UNCHANGED O20

L_A6(O) == /\ O # {}
            /\ O \subseteq V2
            /\ V2' = V2 \ O
            /\ UNCHANGED O20

L_A2(O) == /\ O # {}
            /\ O \subseteq Object
            /\ \A o \in O : O20[o] = O9
            /\ O20' = [x \in Object |-> IF x \in O THEN BaseFinalized ELSE O20[x]]
            /\ UNCHANGED V2

L_A5 == /\ V2 \subseteq {o \in Object : O20[o] = BaseFinalized}
         /\ UNCHANGED <<O20, V2>>

L_Next == (\E O \in (SUBSET Object) \ {{}} : L_A3(O) \/ L_A4(O) \/ L_A6(O) \/ L_A2(O))
           \/ L_A5

L_Fairness == \A o \in Object : WF_vars(L_A2({o}) /\ o \in V2)

L_Init == /\ O20 = [o \in Object |-> O10]
           /\ V2 = {}

\* O16 is the exact level-1 specification, expressed over the projection
\* O20 of the level-2 state.  Level 2 refines level 1: every Spec step,
\* viewed through O20, is an L_Next step (or stutters), and the level-2
\* fairness for A1/A2 together forces the level-1 fairness for L_A2.
O16 == L_Init /\ [][L_Next]_<<O20, V2>> /\ L_Fairness

THEOREM Spec => O16

=============================================================================
