-------------------------------- MODULE OP1 --------------------------------
(***************************************************************************)
(* Level 1 of the distributed scheduler's object lifecycle: the base model  *)
(* in which an object that leaves the registered state simply becomes       *)
(* finalized.  Level 2 (module Solution) refines this level by splitting    *)
(* finalization into the completed and the aborted outcome.                 *)
(*                                                                          *)
(* This module is a helper: it is only used to state the refinement         *)
(* property of the level 2 specification and it does not add any observable *)
(* behaviour of its own.                                                    *)
(***************************************************************************)
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

VARIABLES V1, V2

vars == <<V1, V2>>

Unknown    == "unknown"
Registered == "registered"
Finalized  == "finalized"

ObjectStates == {Unknown, Registered, Finalized}

OP1Assumptions == IsDenumerableSet(Object)

ASSUME OP1Assumptions

UnknownObjects   == {x \in Object : V1[x] = Unknown}
RegisteredObjects == {x \in Object : V1[x] = Registered}
FinalizedObjects == {x \in Object : V1[x] = Finalized}

TypeOK == /\ V1 \in [Object -> ObjectStates]
          /\ V2 \in SUBSET Object

Init == /\ V1 = [x \in Object |-> Unknown]
        /\ V2 = {}

Register(O) == /\ O # {}
               /\ O \subseteq UnknownObjects
               /\ V1' = [x \in Object |-> IF x \in O THEN Registered ELSE V1[x]]
               /\ UNCHANGED V2

Target(O) == /\ O # {}
             /\ O \subseteq (RegisteredObjects \cup FinalizedObjects)
             /\ V2' = V2 \cup O
             /\ UNCHANGED V1

Untarget(O) == /\ O # {}
               /\ O \subseteq V2
               /\ V2' = V2 \ O
               /\ UNCHANGED V1

Finalize(O) == /\ O # {}
               /\ O \subseteq RegisteredObjects
               /\ V1' = [x \in Object |-> IF x \in O THEN Finalized ELSE V1[x]]
               /\ UNCHANGED V2

Done == /\ V2 \subseteq FinalizedObjects
        /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object : \/ Register(O)
                                    \/ Target(O)
                                    \/ Untarget(O)
                                    \/ Finalize(O)
        \/ Done

Fairness == \A x \in Object : WF_vars(x \in V2 /\ Finalize({x}))

Spec == Init /\ [][Next]_vars /\ Fairness

Permanence == \A x \in Object : [](V1[x] = Finalized => [](V1[x] = Finalized))

=============================================================================
