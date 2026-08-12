------------------------------ MODULE Solution ------------------------------
(***************************************************************************)
(* Level 2 of a distributed scheduler's object lifecycle.                   *)
(*                                                                          *)
(* Every object of the denumerable set Object is in one of four states:     *)
(* unknown, registered, completed or aborted.  In addition an arbitrary set *)
(* of objects is targeted, which is an abstract user request and needs no   *)
(* messages.  This level refines the base model (module OP1) by splitting   *)
(* the abstract finalized state of the base model into the two final        *)
(* outcomes completed and aborted; abort is an explicit outcome and not a   *)
(* crash transition.                                                        *)
(*                                                                          *)
(* Every operation acts atomically on a nonempty set of objects.            *)
(***************************************************************************)
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

VARIABLES
    V1,             \* the state of each object
    V2              \* the set of targeted objects

vars == <<V1, V2>>

(***************************************************************************)
(* The four object states of this level.                                    *)
(***************************************************************************)
O10 == "unknown"
O9  == "registered"
O6  == "completed"
O5  == "aborted"

O11 == {O10, O9, O6, O5}

(***************************************************************************)
(* The three object states of the base model, used by the refinement        *)
(* mapping below.                                                           *)
(***************************************************************************)
O4  == "unknown"
O7  == "registered"
O15 == "finalized"

O8  == {O4, O7, O15}

OP2Assumptions == IsDenumerableSet(Object)

ASSUME OP2Assumptions

(***************************************************************************)
(* Derived sets of objects.                                                 *)
(***************************************************************************)
O19 == {x \in Object : V1[x] = O10}      \* the unknown objects
O17 == {x \in Object : V1[x] = O9}       \* the registered objects
O2  == {x \in Object : V1[x] = O6}       \* the completed objects
O1  == {x \in Object : V1[x] = O5}       \* the aborted objects

O12 == O2 \cup O1                        \* the objects with a final outcome
O13 == V2                                \* the targeted objects

O18 == /\ V1 \in [Object -> O11]
       /\ V2 \in SUBSET Object

Init == /\ V1 = [x \in Object |-> O10]
        /\ V2 = {}

(***************************************************************************)
(* Registering the unknown objects of O.                                    *)
(***************************************************************************)
A3(O) == /\ O # {}
         /\ O \subseteq O19
         /\ V1' = [x \in Object |-> IF x \in O THEN O9 ELSE V1[x]]
         /\ UNCHANGED V2

(***************************************************************************)
(* Targeting the objects of O, which must be registered, completed or       *)
(* aborted.                                                                 *)
(***************************************************************************)
A4(O) == /\ O # {}
         /\ O \subseteq (O17 \cup O2 \cup O1)
         /\ V2' = V2 \cup O
         /\ UNCHANGED V1

(***************************************************************************)
(* Removing the objects of O, which are currently targeted, from the        *)
(* target set.                                                              *)
(***************************************************************************)
A6(O) == /\ O # {}
         /\ O \subseteq V2
         /\ V2' = V2 \ O
         /\ UNCHANGED V1

(***************************************************************************)
(* Completing the registered objects of O.                                  *)
(***************************************************************************)
A2(O) == /\ O # {}
         /\ O \subseteq O17
         /\ V1' = [x \in Object |-> IF x \in O THEN O6 ELSE V1[x]]
         /\ UNCHANGED V2

(***************************************************************************)
(* Aborting the registered objects of O.                                    *)
(***************************************************************************)
A1(O) == /\ O # {}
         /\ O \subseteq O17
         /\ V1' = [x \in Object |-> IF x \in O THEN O5 ELSE V1[x]]
         /\ UNCHANGED V2

(***************************************************************************)
(* Every targeted object has a final outcome.                               *)
(***************************************************************************)
A5 == /\ V2 \subseteq O12
      /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object : \/ A3(O)
                                    \/ A4(O)
                                    \/ A6(O)
                                    \/ A2(O)
                                    \/ A1(O)
        \/ A5

(***************************************************************************)
(* A targeted object must eventually reach a final outcome, which may be    *)
(* either completion or abortion.                                           *)
(***************************************************************************)
O3 == \A x \in Object : /\ WF_vars(x \in V2 /\ A2({x}))
                        /\ WF_vars(x \in V2 /\ A1({x}))

Spec == Init /\ [][Next]_vars /\ O3

(***************************************************************************)
(* A completed object stays completed and an aborted object stays aborted.  *)
(***************************************************************************)
O14 == \A x \in Object : /\ [](V1[x] = O6 => [](V1[x] = O6))
                         /\ [](V1[x] = O5 => [](V1[x] = O5))

(***************************************************************************)
(* The refinement mapping onto the base model: both final outcomes are      *)
(* projected onto the finalized state of the base model, all other states   *)
(* and the target set are left unchanged.                                   *)
(***************************************************************************)
O20 == [x \in Object |-> IF V1[x] \in {O6, O5} THEN O15 ELSE V1[x]]

OP1 == INSTANCE OP1 WITH V1 <- O20, V2 <- V2

O16 == OP1!Spec

=============================================================================
