-------------------------------- MODULE Level2 --------------------------------
(***************************************************************************)
(* Level 2 of the distributed scheduler's object lifecycle: registration,   *)
(* targeting, and the two terminal data outcomes (completion and abort).    *)
(* There is no purging and no deletion of metadata at this level.           *)
(*                                                                          *)
(* The level-3 module instantiates this module under the refinement         *)
(* mapping that projects purged objects back onto completed ones.           *)
(***************************************************************************)
CONSTANT Object

VARIABLES state,          \* lifecycle state of every object
          targets         \* the set of objects the user has asked for

vars == <<state, targets>>

-----------------------------------------------------------------------------
(* The lifecycle states of level 2. *)

Unknown    == "unknown"
Registered == "registered"
Completed  == "completed"
Aborted    == "aborted"

ObjectState == {Unknown, Registered, Completed, Aborted}

(* States from which an object may be targeted, and states in which an      *)
(* object counts as settled for the purposes of Done.                       *)
TargetableState == {Registered, Completed, Aborted}
SettledState    == {Completed, Aborted}

UnknownObjects    == {o \in Object : state[o] = Unknown}
RegisteredObjects == {o \in Object : state[o] = Registered}
CompletedObjects  == {o \in Object : state[o] = Completed}
AbortedObjects    == {o \in Object : state[o] = Aborted}

TypeOK == /\ state \in [Object -> ObjectState]
          /\ targets \subseteq Object

Init == /\ state = [o \in Object |-> Unknown]
        /\ targets = {}

-----------------------------------------------------------------------------
(* Every operation acts atomically on a nonempty set of objects. *)

SetState(O, s) == [o \in Object |-> IF o \in O THEN s ELSE state[o]]

Register(O) == /\ O /= {}
               /\ \A o \in O : state[o] = Unknown
               /\ state' = SetState(O, Registered)
               /\ UNCHANGED targets

Target(O) == /\ O /= {}
             /\ \A o \in O : state[o] \in TargetableState
             /\ targets' = targets \cup O
             /\ UNCHANGED state

Untarget(O) == /\ O /= {}
               /\ O \subseteq targets
               /\ targets' = targets \ O
               /\ UNCHANGED state

Complete(O) == /\ O /= {}
               /\ \A o \in O : state[o] = Registered
               /\ state' = SetState(O, Completed)
               /\ UNCHANGED targets

Abort(O) == /\ O /= {}
            /\ \A o \in O : state[o] = Registered
            /\ state' = SetState(O, Aborted)
            /\ UNCHANGED targets

Done == /\ \A o \in targets : state[o] \in SettledState
        /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object : \/ Register(O)
                                    \/ Target(O)
                                    \/ Untarget(O)
                                    \/ Complete(O)
                                    \/ Abort(O)
        \/ Done

Fairness == \A o \in Object : /\ WF_vars(o \in targets /\ Complete({o}))
                              /\ WF_vars(o \in targets /\ Abort({o}))

Spec == Init /\ [][Next]_vars /\ Fairness
=============================================================================
