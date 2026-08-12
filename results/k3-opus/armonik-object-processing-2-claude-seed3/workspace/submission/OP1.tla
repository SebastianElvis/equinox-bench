---------------------------------- MODULE OP1 ----------------------------------
(***************************************************************************)
(* Level 1 (base model) of the scheduler's object lifecycle.  An object is  *)
(* unknown until it is registered, and a registered object is eventually    *)
(* finalized.  Finalization is abstract here: level 2 splits it into a      *)
(* completed and an aborted outcome.                                        *)
(***************************************************************************)
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

OP1Assumptions == IsDenumerableSet(Object)

ASSUME OP1Assumptions

VARIABLES V1, V2

vars == <<V1, V2>>

(* The lifecycle states of the base model. *)
Unknown    == "unknown"
Registered == "registered"
Finalized  == "finalized"

ObjectState == {Unknown, Registered, Finalized}

(* Derived sets. *)
UnknownObjects    == {o \in Object : V1[o] = Unknown}
RegisteredObjects == {o \in Object : V1[o] = Registered}
FinalizedObjects  == {o \in Object : V1[o] = Finalized}

TypeOK == /\ V1 \in [Object -> ObjectState]
          /\ V2 \subseteq Object

Init == /\ V1 = [o \in Object |-> Unknown]
        /\ V2 = {}

(* Register the unknown objects in O. *)
Register(O) == /\ O # {}
               /\ O \subseteq UnknownObjects
               /\ V1' = [o \in Object |-> IF o \in O THEN Registered ELSE V1[o]]
               /\ UNCHANGED V2

(* Target the registered or finalized objects in O. *)
Target(O) == /\ O # {}
             /\ O \subseteq (RegisteredObjects \cup FinalizedObjects)
             /\ V2' = V2 \cup O
             /\ UNCHANGED V1

(* Drop the currently targeted objects in O. *)
Untarget(O) == /\ O # {}
               /\ O \subseteq V2
               /\ V2' = V2 \ O
               /\ UNCHANGED V1

(* Finalize the registered objects in O. *)
Finalize(O) == /\ O # {}
               /\ O \subseteq RegisteredObjects
               /\ V1' = [o \in Object |-> IF o \in O THEN Finalized ELSE V1[o]]
               /\ UNCHANGED V2

AllTargetsFinalized == V2 \subseteq FinalizedObjects

(* Every targeted object is finalized: nothing is left to do. *)
Done == /\ AllTargetsFinalized
        /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object : \/ Register(O)
                                    \/ Target(O)
                                    \/ Untarget(O)
                                    \/ Finalize(O)
        \/ Done

Fairness == \A o \in Object : WF_vars(o \in V2 /\ Finalize({o}))

Spec == Init /\ [][Next]_vars /\ Fairness

Stability == \A o \in Object : [](V1[o] = Finalized => [](V1[o] = Finalized))
================================================================================
