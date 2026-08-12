---------------------------- MODULE Solution ----------------------------
(* Base object lifecycle of a distributed scheduler.                    *)

EXTENDS FiniteSets

CONSTANTS
    Object,                 \* denumerable set of object identifiers
    IsDenumerableSet(_)     \* abstract denumerability test, replaced by
                            \* IsFiniteSet for the finite evaluation

OP1Assumptions == IsDenumerableSet(Object)
ASSUME OP1Assumptions

\* ------------------------------------------------------------------
\* Allowed lifecycle states.
O12 == "Unknown"
O11 == "Registered"
O9  == "Finalized"

O10 == {O12, O11, O9}      \* the set of allowed lifecycle states

VARIABLES V1, V2
vars == <<V1, V2>>

\* ------------------------------------------------------------------
\* Type correctness, split into its two conjuncts and combined.
O1  == V1 \in [Object -> O10]
O2  == V2 \subseteq Object
O20 == O1 /\ O2

\* ------------------------------------------------------------------
\* Derived, state-indexed sets.
O21 == {o \in Object : V1[o] = O12}    \* unknown objects
O18 == {o \in Object : V1[o] = O11}    \* registered objects
O6  == {o \in Object : V1[o] = O9}     \* finalized objects

\* Auxiliary combined sets. These do not affect any transition or
\* property; they only restate information already present above.
O8  == O18 \cup O6                     \* registered or already finalized
O7  == V2 \subseteq O6                 \* every current target is finalized
O13 == O21 \cup O18 \cup O6            \* every object is in exactly one state
O14 == O21 \cap V2                     \* unknown objects that are targeted
O15 == O18 \cap V2                     \* registered objects that are targeted
O17 == O6  \cap V2                     \* finalized objects that are targeted

\* ------------------------------------------------------------------
Init ==
    /\ V1 = [o \in Object |-> O12]
    /\ V2 = {}

\* Register: unknown objects become registered.
A2(O) ==
    /\ O # {}
    /\ O \subseteq O21
    /\ V1' = [o \in Object |-> IF o \in O THEN O11 ELSE V1[o]]
    /\ UNCHANGED V2

\* Target: registered or already-finalized objects are added to the
\* target set, representing a user request for finalization.
A3(O) ==
    /\ O # {}
    /\ O \subseteq O8
    /\ V2' = V2 \cup O
    /\ UNCHANGED V1

\* Untarget: currently targeted objects are removed from the target set.
A5(O) ==
    /\ O # {}
    /\ O \subseteq V2
    /\ V2' = V2 \ O
    /\ UNCHANGED V1

\* Finalize: registered objects become finalized.
A1(O) ==
    /\ O # {}
    /\ O \subseteq O18
    /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
    /\ UNCHANGED V2

\* Terminating action: enabled once every target has been finalized.
A4 ==
    /\ O7
    /\ UNCHANGED vars

Next ==
    \/ \E O \in (SUBSET Object) \ {{}} : A1(O) \/ A2(O) \/ A3(O) \/ A5(O)
    \/ A4

\* Weak fairness of the singleton finalization action while the object
\* is targeted.
O5 == \A o \in Object : WF_vars(A1({o}) /\ o \in V2)

Spec == Init /\ [][Next]_vars /\ O5

\* ------------------------------------------------------------------
\* Properties.

\* No unknown object is targeted.
O19 == \A o \in Object : o \in V2 => V1[o] # O12

\* Finalization is permanent.
O16 == \A o \in Object : [](V1[o] = O9 => [](V1[o] = O9))

\* An object that eventually remains targeted eventually finalizes.
O3 == \A o \in Object : (<>[](o \in V2)) => <>(V1[o] = O9)

\* Every targeted object eventually finalizes or leaves the target set.
O4 == \A o \in Object : [](o \in V2 => <>(V1[o] = O9 \/ o \notin V2))

=============================================================================
