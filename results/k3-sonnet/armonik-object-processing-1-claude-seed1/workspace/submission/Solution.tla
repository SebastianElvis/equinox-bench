---------------------------- MODULE Solution ----------------------------
(* Base object lifecycle of a distributed scheduler.                     *)
EXTENDS FiniteSets

CONSTANT Object
CONSTANT IsDenumerableSet(_)

VARIABLES V1, V2

vars == <<V1, V2>>

\* -------------------------------------------------------------------
\* Allowed lifecycle states.
O12 == "unknown"
O11 == "registered"
O9  == "finalized"

O1  == {O12, O11, O9}            \* the set of allowed states

\* Assumption: Object is a denumerable set (replaced by a finite-set
\* test for the finite evaluation via the config override).
OP1Assumptions == IsDenumerableSet(Object)
ASSUME OP1Assumptions

\* -------------------------------------------------------------------
\* Derived sets of objects, keyed by their current lifecycle state.
O21 == {o \in Object : V1[o] = O12}   \* unknown objects
O18 == {o \in Object : V1[o] = O11}   \* registered objects
O6  == {o \in Object : V1[o] = O9}    \* finalized objects

\* -------------------------------------------------------------------
\* Type-correctness, split by variable and combined.
O2  == V1 \in [Object -> O1]          \* V1 is well typed
O7  == V2 \subseteq Object            \* V2 is well typed
O20 == O2 /\ O7                       \* checks both variable types

\* -------------------------------------------------------------------
\* Well-formedness facts about the state partition (auxiliary, do not
\* change visible behavior).
O13 == O21 \cup O18 \cup O6 = Object                       \* covering
O14 == /\ O21 \cap O18 = {}
       /\ O21 \cap O6  = {}
       /\ O18 \cap O6  = {}                                 \* disjoint
O15 == \A o \in Object : V1[o] \in O1                       \* pointwise typing
O17 == \A o \in V2 : o \notin O21                           \* targets are known

\* Nonempty subsets of Object: the operand domain of every parameterized
\* operation.
O8 == (SUBSET Object) \ {{}}

Init == /\ V1 = [o \in Object |-> O12]
        /\ V2 = {}

\* A2(O): unknown objects in O become registered.
A2(O) == /\ O \in O8
         /\ O \subseteq O21
         /\ V1' = [o \in Object |-> IF o \in O THEN O11 ELSE V1[o]]
         /\ UNCHANGED V2

\* A3(O): registered or already-finalized objects in O are targeted.
A3(O) == /\ O \in O8
         /\ O \subseteq (O18 \cup O6)
         /\ V2' = V2 \cup O
         /\ UNCHANGED V1

\* A5(O): currently targeted objects in O are un-targeted.
A5(O) == /\ O \in O8
         /\ O \subseteq V2
         /\ V2' = V2 \ O
         /\ UNCHANGED V1

\* A1(O): registered objects in O become finalized.
A1(O) == /\ O \in O8
         /\ O \subseteq O18
         /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
         /\ UNCHANGED V2

O10 == V2 \subseteq O6                \* every target is finalized

\* A4: the terminating action, enabled once every target has finalized.
A4 == /\ O10
      /\ UNCHANGED vars

Next == (\E O \in O8 : A2(O) \/ A3(O) \/ A5(O) \/ A1(O)) \/ A4

\* Weak fairness of the singleton finalization action, per object.
O5 == \A o \in Object : WF_vars(A1({o}))

Spec == Init /\ [][Next]_vars /\ O5

\* -------------------------------------------------------------------
\* Properties.

\* No unknown object is ever targeted.
O19 == V2 \cap O21 = {}

\* Finalization is permanent.
O16 == \A o \in Object : [](V1[o] = O9 => [](V1[o] = O9))

\* An object that eventually remains targeted eventually finalizes.
O3 == \A o \in Object : (<>[](o \in V2)) => <>(V1[o] = O9)

\* Every targeted object eventually finalizes or leaves the target set.
O4 == \A o \in Object : (o \in V2) ~> (V1[o] = O9 \/ o \notin V2)

===========================================================================
