---------------------------- MODULE Solution ----------------------------
(* Base object lifecycle of a distributed scheduler.                     *)
EXTENDS FiniteSets

CONSTANT Object
CONSTANT IsDenumerableSet(_)

OP1Assumptions == IsDenumerableSet(Object)

ASSUME OP1Assumptions

VARIABLES V1, V2

vars == <<V1, V2>>

\* Allowed lifecycle states.
O12 == "Unknown"
O11 == "Registered"
O9  == "Finalized"

States == {O12, O11, O9}

\* Derived sets by lifecycle state.
O21 == {o \in Object : V1[o] = O12}   \* unknown objects
O18 == {o \in Object : V1[o] = O11}   \* registered objects
O6  == {o \in Object : V1[o] = O9}    \* finalized objects

Init == /\ V1 = [o \in Object |-> O12]
        /\ V2 = {}

\* A2(O): unknown objects in O become registered.
A2(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] = O12
         /\ V1' = [o \in Object |-> IF o \in O THEN O11 ELSE V1[o]]
         /\ UNCHANGED V2

\* A3(O): registered or already-finalized objects in O are targeted.
A3(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] \in {O11, O9}
         /\ V2' = V2 \cup O
         /\ UNCHANGED V1

\* A5(O): currently targeted objects in O are untargeted.
A5(O) == /\ O # {}
         /\ O \subseteq V2
         /\ V2' = V2 \ O
         /\ UNCHANGED V1

\* A1(O): registered objects in O become finalized.
A1(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] = O11
         /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
         /\ UNCHANGED V2

\* A4: terminating action, enabled once every target is finalized.
A4 == /\ \A o \in V2 : V1[o] = O9
      /\ UNCHANGED vars

Next == \/ \E O \in (SUBSET Object) \ {{}} : A2(O) \/ A3(O) \/ A5(O) \/ A1(O)
        \/ A4

\* Weak fairness on singleton finalization while the object stays targeted.
O5 == \A o \in Object : WF_vars(A1({o}))

Spec == Init /\ [][Next]_vars /\ O5

\* Type invariant for both variables.
O20 == /\ V1 \in [Object -> States]
       /\ V2 \subseteq Object

\* No unknown object is targeted.
O19 == \A o \in Object : o \in V2 => V1[o] # O12

\* Finalization is permanent.
O16 == \A o \in Object : [](V1[o] = O9 => [](V1[o] = O9))

\* An object that eventually remains targeted eventually finalizes.
O3 == \A o \in Object : (<>[](o \in V2)) => <>(V1[o] = O9)

\* Every targeted object eventually finalizes or leaves the target set.
O4 == \A o \in Object : (o \in V2) ~> (V1[o] = O9 \/ o \notin V2)

=============================================================================
