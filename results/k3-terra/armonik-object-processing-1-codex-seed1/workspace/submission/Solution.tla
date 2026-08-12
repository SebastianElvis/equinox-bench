---------------- MODULE Solution ----------------
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

\* The finite configuration replaces this abstract assumption with IsFiniteSet.
OP1Assumptions == IsDenumerableSet(Object)
ASSUME OP1Assumptions

\* Lifecycle values.
O12 == "unknown"
O11 == "registered"
O9 == "finalized"

\* The complete lifecycle-value set.
O1 == {O12, O11, O9}

VARIABLES V1, V2

vars == <<V1, V2>>

\* Object classes derived from V1.
O21 == {o \in Object : V1[o] = O12}
O18 == {o \in Object : V1[o] = O11}
O6 == {o \in Object : V1[o] = O9}

\* Useful derived sets for the lifecycle actions.
O2 == O18 \cup O6
O7 == O18 \cap V2
O8 == O6 \cap V2
O10 == V2 \setminus O6
O13 == O21 \cap V2
O14 == V2 \subseteq O6
O15 == V2 # {}
O17 == O7 # {}

O20 ==
    /\ V1 \in [Object -> O1]
    /\ V2 \subseteq Object

Init ==
    /\ V1 = [o \in Object |-> O12]
    /\ V2 = {}

\* Register a nonempty set of currently unknown objects.
A2(O) ==
    /\ O \in SUBSET Object
    /\ O # {}
    /\ O \subseteq O21
    /\ V1' = [o \in Object |-> IF o \in O THEN O11 ELSE V1[o]]
    /\ UNCHANGED V2

\* Target a nonempty set of registered or finalized objects.
A3(O) ==
    /\ O \in SUBSET Object
    /\ O # {}
    /\ O \subseteq O2
    /\ UNCHANGED V1
    /\ V2' = V2 \cup O

\* Remove a nonempty set of currently targeted objects.
A5(O) ==
    /\ O \in SUBSET Object
    /\ O # {}
    /\ O \subseteq V2
    /\ UNCHANGED V1
    /\ V2' = V2 \setminus O

\* Finalize a nonempty set of registered, targeted objects.
A1(O) ==
    /\ O \in SUBSET Object
    /\ O # {}
    /\ O \subseteq O7
    /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
    /\ UNCHANGED V2

\* The scheduler can terminate when all remaining targets are finalized.
A4 ==
    /\ O14
    /\ UNCHANGED vars

Next ==
    \/ (\E O \in SUBSET Object : A2(O))
    \/ (\E O \in SUBSET Object : A3(O))
    \/ (\E O \in SUBSET Object : A5(O))
    \/ (\E O \in SUBSET Object : A1(O))
    \/ A4

\* Each targeted object has weakly fair singleton finalization.
O5 == \A o \in Object : WF_vars(A1({o}))

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ O5

\* A target can never be unknown.
O19 == V2 \cap O21 = {}

\* A finalized object cannot return to another lifecycle state.
O16 == \A o \in Object : V1[o] = O9 => V1'[o] = O9

\* If an object eventually remains targeted, it eventually finalizes.
O3 ==
    \A o \in Object :
        (<>[](o \in V2)) => <>(V1[o] = O9)

\* A target eventually finalizes or is removed from the target set.
O4 ==
    \A o \in Object :
        (o \in V2) ~> ((V1[o] = O9) \/ (o \notin V2))

=================================================
