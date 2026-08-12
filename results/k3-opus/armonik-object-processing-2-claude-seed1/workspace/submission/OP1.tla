------------------------------- MODULE OP1 -------------------------------
(***************************************************************************)
(* Level 1 of the distributed scheduler's object lifecycle: the base model *)
(* in which an object is either unknown, registered, or finalized.  Level  *)
(* 2 (module Solution) refines this model by splitting the abstract        *)
(* finalized outcome into the completed and the aborted outcomes.          *)
(*                                                                         *)
(* There are no messages: targeting is an abstract user request.  Every    *)
(* operation atomically changes a nonempty set of objects.                 *)
(***************************************************************************)

CONSTANTS Object, IsDenumerableSet(_)

OP1Assumptions == IsDenumerableSet(Object)

ASSUME OP1Assumptions

VARIABLES
    V1,     \* the state of each object
    V2      \* the set of objects targeted by the user

vars == <<V1, V2>>

(***************************************************************************)
(* The object states of the base model.                                    *)
(***************************************************************************)
O10 == "unknown"
O9  == "registered"
O8  == "finalized"

O7  == {O10, O9, O8}

O18 == /\ V1 \in [Object -> O7]
       /\ V2 \subseteq Object

(***************************************************************************)
(* Derived sets of objects.                                                *)
(***************************************************************************)
O19 == {o \in Object : V1[o] = O10}
O17 == {o \in Object : V1[o] = O9}
O4  == {o \in Object : V1[o] = O8}

(* The targeted objects that have not been finalized yet. *)
O15 == {o \in V2 : V1[o] # O8}

(* Every targeted object has been finalized. *)
O13 == \A o \in V2 : V1[o] = O8

(***************************************************************************)
(* Initially every object is unknown and no object is targeted.            *)
(***************************************************************************)
Init == /\ V1 = [o \in Object |-> O10]
        /\ V2 = {}

(***************************************************************************)
(* Registration turns unknown objects into registered ones.                *)
(***************************************************************************)
A3(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] = O10
         /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
         /\ UNCHANGED V2

(***************************************************************************)
(* Targeting adds registered or finalized objects to the target set.       *)
(***************************************************************************)
A4(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] \in {O9, O8}
         /\ V2' = V2 \cup O
         /\ UNCHANGED V1

(***************************************************************************)
(* Untargeting removes current targets from the target set.                *)
(***************************************************************************)
A6(O) == /\ O # {}
         /\ O \subseteq V2
         /\ V2' = V2 \ O
         /\ UNCHANGED V1

(***************************************************************************)
(* Finalization turns registered objects into finalized ones.              *)
(***************************************************************************)
O11(O) == /\ O # {}
          /\ O \subseteq Object
          /\ \A o \in O : V1[o] = O9
          /\ V1' = [o \in Object |-> IF o \in O THEN O8 ELSE V1[o]]
          /\ UNCHANGED V2

(***************************************************************************)
(* The scheduler is done once every target has been finalized.  The step   *)
(* leaves the whole state unchanged.                                       *)
(***************************************************************************)
A5 == /\ O13
      /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object : \/ A3(O)
                                    \/ A4(O)
                                    \/ A6(O)
                                    \/ O11(O)
        \/ A5

(***************************************************************************)
(* Every targeted object is eventually finalized.                          *)
(***************************************************************************)
O3 == \A o \in Object : WF_vars(o \in V2 /\ O11({o}))

Spec == Init /\ [][Next]_vars /\ O3

(***************************************************************************)
(* Finalization is permanent.                                              *)
(***************************************************************************)
O12 == [][\A o \in Object : V1[o] = O8 => V1'[o] = O8]_vars

===========================================================================
