-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Level 2 of the distributed scheduler's object lifecycle.  This level     *)
(* refines the base model OP1 by splitting the abstract finalized state     *)
(* into two explicit final outcomes: completed and aborted.  Aborting is a  *)
(* regular final outcome of an object, not a crash: there are no retries,   *)
(* no deletion or purge, no messages and no object contents in this model.  *)
(*                                                                          *)
(* V1 records the lifecycle state of every object, V2 is the set of objects *)
(* the user currently targets.  Targeting is an abstract user request, so   *)
(* no messages are exchanged; each operation atomically changes a nonempty  *)
(* set of objects.                                                          *)
(***************************************************************************)
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

OP2Assumptions == IsDenumerableSet(Object)

ASSUME OP2Assumptions

VARIABLES V1, V2

vars == <<V1, V2>>

(***************************************************************************)
(* The lifecycle states of this level, and the finalized state of the base  *)
(* model onto which the two final outcomes are projected.                   *)
(***************************************************************************)
O10 == "unknown"
O9  == "registered"
O6  == "completed"
O5  == "aborted"
O4  == "finalized"

O7 == {O10, O9, O6, O5}

(***************************************************************************)
(* Derived sets of objects.                                                 *)
(***************************************************************************)
O19 == {o \in Object : V1[o] = O10}          \* unknown objects
O17 == {o \in Object : V1[o] = O9}           \* registered objects
O2  == {o \in Object : V1[o] = O6}           \* completed objects
O1  == {o \in Object : V1[o] = O5}           \* aborted objects

O8  == O2 \cup O1                            \* objects with a final outcome
O15 == O17 \cup O8                           \* objects that may be targeted

O18 == /\ V1 \in [Object -> O7]
       /\ V2 \subseteq Object

Init == /\ V1 = [o \in Object |-> O10]
        /\ V2 = {}

(* Register the unknown objects in O. *)
A3(O) == /\ O # {}
         /\ O \subseteq O19
         /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
         /\ UNCHANGED V2

(* Target the registered, completed or aborted objects in O. *)
A4(O) == /\ O # {}
         /\ O \subseteq O15
         /\ V2' = V2 \cup O
         /\ UNCHANGED V1

(* Drop the currently targeted objects in O. *)
A6(O) == /\ O # {}
         /\ O \subseteq V2
         /\ V2' = V2 \ O
         /\ UNCHANGED V1

(* Complete the registered objects in O. *)
A2(O) == /\ O # {}
         /\ O \subseteq O17
         /\ V1' = [o \in Object |-> IF o \in O THEN O6 ELSE V1[o]]
         /\ UNCHANGED V2

(* Abort the registered objects in O. *)
A1(O) == /\ O # {}
         /\ O \subseteq O17
         /\ V1' = [o \in Object |-> IF o \in O THEN O5 ELSE V1[o]]
         /\ UNCHANGED V2

(* Every targeted object has reached a final outcome. *)
O12 == V2 \subseteq O8

(* Nothing is left to do for the targeted objects. *)
A5 == /\ O12
      /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object : \/ A3(O)
                                    \/ A4(O)
                                    \/ A6(O)
                                    \/ A2(O)
                                    \/ A1(O)
        \/ A5

(***************************************************************************)
(* A targeted object never leaves the states from which it can be targeted. *)
(***************************************************************************)
O13 == V2 \subseteq O15

(***************************************************************************)
(* While an object is targeted, both completing it and aborting it are      *)
(* weakly fair, so a targeted registered object cannot be ignored forever.  *)
(***************************************************************************)
O3 == \A o \in Object : /\ WF_vars(o \in V2 /\ A2({o}))
                        /\ WF_vars(o \in V2 /\ A1({o}))

Spec == Init /\ [][Next]_vars /\ O3

(* Completion and abortion are each permanent. *)
O14 == \A o \in Object : /\ [](V1[o] = O6 => [](V1[o] = O6))
                         /\ [](V1[o] = O5 => [](V1[o] = O5))

(***************************************************************************)
(* Refinement of the base model: both final outcomes are projected onto the *)
(* finalized state of OP1, all other states and the target set are kept.    *)
(***************************************************************************)
O20 == [o \in Object |-> IF V1[o] \in {O6, O5} THEN O4 ELSE V1[o]]

O11 == INSTANCE OP1 WITH V1 <- O20, V2 <- V2

O16 == O11!Spec
================================================================================
