-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Base object lifecycle of a distributed scheduler.                       *)
(*                                                                         *)
(* Every object identifier is in one of three lifecycle states: unknown    *)
(* (O12), registered (O11) or finalized (O9).  A second variable holds the *)
(* set of *targeted* objects, i.e. the objects for which a user has        *)
(* requested that an existing object become finalized.                     *)
(*                                                                         *)
(* This is the most abstract level: there are no messages, no object       *)
(* contents, no deletion, no crashes, no retries, and no notion of a       *)
(* finalization that fails or aborts.                                      *)
(***************************************************************************)
EXTENDS FiniteSets

(***************************************************************************)
(* Object is a denumerable set of object identifiers.  A finite evaluation *)
(* replaces the denumerability test by IsFiniteSet.                        *)
(***************************************************************************)
CONSTANTS Object, IsDenumerableSet(_)

OP1Assumptions == IsDenumerableSet(Object)

ASSUME OP1Assumptions

(***************************************************************************)
(* The lifecycle states.                                                   *)
(***************************************************************************)
O12 == "unknown"        \* the object identifier is not known yet
O11 == "registered"     \* the object exists but is not finalized
O9  == "finalized"      \* the object has been finalized

O10 == {O12, O11, O9}   \* the allowed lifecycle states

(***************************************************************************)
(* V1 assigns a lifecycle state to every object, V2 is the set of targeted *)
(* objects.                                                                *)
(***************************************************************************)
VARIABLES V1, V2

vars == <<V1, V2>>

(***************************************************************************)
(* Derived sets.                                                           *)
(***************************************************************************)
O21 == {o \in Object : V1[o] = O12}     \* the unknown objects
O18 == {o \in Object : V1[o] = O11}     \* the registered objects
O6  == {o \in Object : V1[o] = O9}      \* the finalized objects

O13 == O18 \cup O6                      \* the objects that exist
O7  == Object \ V2                      \* the objects that are not targeted
O8  == V2 \ O6                          \* targeted objects still to finalize

(***************************************************************************)
(* Type correctness.                                                       *)
(***************************************************************************)
O20 == /\ V1 \in [Object -> O10]
       /\ V2 \subseteq Object

(***************************************************************************)
(* Initially every object is unknown and nothing is targeted.              *)
(***************************************************************************)
Init == /\ V1 = [o \in Object |-> O12]
        /\ V2 = {}

(***************************************************************************)
(* Transitions.  Each operation atomically handles a nonempty set O of     *)
(* objects and leaves everything it does not name unchanged.               *)
(***************************************************************************)

\* Register the unknown objects in O.
A2(O) == /\ O # {}
         /\ \A o \in O : V1[o] = O12
         /\ V1' = [o \in Object |-> IF o \in O THEN O11 ELSE V1[o]]
         /\ UNCHANGED V2

\* Target the objects in O: they must already exist (be registered or be
\* finalized already).
A3(O) == /\ O # {}
         /\ \A o \in O : V1[o] \in {O11, O9}
         /\ V2' = V2 \cup O
         /\ UNCHANGED V1

\* Drop the objects in O from the target set; they must be targeted now.
A5(O) == /\ O # {}
         /\ O \subseteq V2
         /\ V2' = V2 \ O
         /\ UNCHANGED V1

\* Finalize the registered objects in O.
A1(O) == /\ O # {}
         /\ \A o \in O : V1[o] = O11
         /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
         /\ UNCHANGED V2

\* Every target is finalized: nothing is left to do.
O17 == \A o \in V2 : V1[o] = O9

A4 == /\ O17
      /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object : \/ A2(O)
                                    \/ A3(O)
                                    \/ A5(O)
                                    \/ A1(O)
       \/ A4

(***************************************************************************)
(* Fairness: a targeted object must eventually be finalized.               *)
(***************************************************************************)
O5 == \A o \in Object : WF_vars(o \in V2 /\ A1({o}))

Spec == Init /\ [][Next]_vars /\ O5

(***************************************************************************)
(* Safety properties.                                                      *)
(***************************************************************************)

\* No unknown object is targeted.
O19 == \A o \in V2 : V1[o] # O12

\* Finalization is permanent.
O16 == [][\A o \in Object : V1[o] = O9 => V1'[o] = O9]_vars

O14 == V2 \subseteq O13         \* only existing objects are targeted
O15 == O21 \cap V2 = {}         \* no unknown object is targeted
O1  == O20 /\ O19               \* the safety invariant

(***************************************************************************)
(* Liveness properties.                                                    *)
(***************************************************************************)

\* An object that eventually remains targeted eventually finalizes.
O3 == \A o \in Object : <>[](o \in V2) => <>(V1[o] = O9)

\* Every targeted object eventually finalizes or leaves the target set.
O4 == \A o \in Object : (o \in V2) ~> (V1[o] = O9 \/ o \notin V2)

O2 == O3 /\ O4                  \* the liveness properties

=================================================================================
