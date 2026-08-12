----------------------------- MODULE Solution -----------------------------
(***************************************************************************)
(* Level 2 of the distributed scheduler's object lifecycle.  It refines    *)
(* the base model (module OP1) by splitting the abstract finalized outcome *)
(* into the two explicit outcomes completed and aborted.  Aborting is a    *)
(* final outcome of an object, not a crash: there are no retries, no       *)
(* deletion, no purging, no messages and no object contents.               *)
(*                                                                         *)
(* There are no messages: targeting is an abstract user request.  Every    *)
(* operation atomically changes a nonempty set of objects.                 *)
(***************************************************************************)
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

OP2Assumptions == IsDenumerableSet(Object)

ASSUME OP2Assumptions

VARIABLES
    V1,     \* the state of each object
    V2      \* the set of objects targeted by the user

vars == <<V1, V2>>

(***************************************************************************)
(* The allowed object states.                                              *)
(***************************************************************************)
O10 == "unknown"
O9  == "registered"
O6  == "completed"
O5  == "aborted"

O18 == /\ V1 \in [Object -> {O10, O9, O6, O5}]
       /\ V2 \subseteq Object

(***************************************************************************)
(* Derived sets of objects.                                                *)
(***************************************************************************)
O19 == {o \in Object : V1[o] = O10}
O17 == {o \in Object : V1[o] = O9}
O2  == {o \in Object : V1[o] = O6}
O1  == {o \in Object : V1[o] = O5}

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
(* Targeting adds registered, completed or aborted objects to the target   *)
(* set.                                                                    *)
(***************************************************************************)
A4(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] \in {O9, O6, O5}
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
(* Completion turns registered objects into completed ones.                *)
(***************************************************************************)
A2(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] = O9
         /\ V1' = [o \in Object |-> IF o \in O THEN O6 ELSE V1[o]]
         /\ UNCHANGED V2

(***************************************************************************)
(* Aborting turns registered objects into aborted ones.                    *)
(***************************************************************************)
A1(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] = O9
         /\ V1' = [o \in Object |-> IF o \in O THEN O5 ELSE V1[o]]
         /\ UNCHANGED V2

(***************************************************************************)
(* The scheduler is done once every target has been completed or aborted.  *)
(* The step leaves the whole state unchanged.                              *)
(***************************************************************************)
A5 == /\ \A o \in V2 : V1[o] \in {O6, O5}
      /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object : \/ A3(O)
                                    \/ A4(O)
                                    \/ A6(O)
                                    \/ A2(O)
                                    \/ A1(O)
        \/ A5

(***************************************************************************)
(* While an object is targeted, both completing it and aborting it are     *)
(* weakly fair, so a targeted registered object eventually reaches a final *)
(* state.                                                                  *)
(***************************************************************************)
O3 == \A o \in Object : /\ WF_vars(o \in V2 /\ A2({o}))
                        /\ WF_vars(o \in V2 /\ A1({o}))

Spec == Init /\ [][Next]_vars /\ O3

(***************************************************************************)
(* Completion and abortion are each permanent.                             *)
(***************************************************************************)
O14 == [][\A o \in Object : /\ V1[o] = O6 => V1'[o] = O6
                            /\ V1[o] = O5 => V1'[o] = O5]_vars

(***************************************************************************)
(* Refinement of the base model: both completed and aborted objects are    *)
(* projected onto the finalized state of level 1, every other state is     *)
(* left unchanged, and the target set is not changed by the projection.    *)
(***************************************************************************)
O20 == INSTANCE OP1
         WITH V1 <- [o \in Object |-> IF V1[o] \in {O6, O5} THEN "finalized"
                                                           ELSE V1[o]],
              V2 <- V2

O16 == O20!Spec

(***************************************************************************)
(* The names of the base model, made available through the projection.     *)
(* They are auxiliary: they do not constrain the behavior of this module.  *)
(***************************************************************************)
O8      == O20!O8
O7      == O20!O7
O4      == O20!O4
O15     == O20!O15
O13     == O20!O13
O11(O)  == O20!O11(O)
O12     == O20!O12

===========================================================================
