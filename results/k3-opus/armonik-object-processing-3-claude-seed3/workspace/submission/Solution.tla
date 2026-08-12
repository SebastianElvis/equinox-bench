------------------------------- MODULE Solution -------------------------------
(***************************************************************************)
(* Level 3 of a distributed scheduler's object lifecycle.  Level 3 extends  *)
(* level 2 (registration, targeting, completion and abort) with two further *)
(* operations:                                                              *)
(*                                                                          *)
(*   - purging, which frees the data of a completed object but retains its  *)
(*     metadata, and                                                        *)
(*   - deletion, which removes the metadata of an object.                   *)
(*                                                                          *)
(* There are no messages: every operation acts atomically on a nonempty set *)
(* of objects.                                                              *)
(***************************************************************************)
EXTENDS FiniteSets

CONSTANT Object                 \* the denumerable set of objects

(* Object is denumerable.  Model checking replaces this operator by         *)
(* IsFiniteSet and Object by a finite set of identifiers.                   *)
IsDenumerableSet(S) == TRUE

OP3Assumptions == IsDenumerableSet(Object)

ASSUME OP3Assumptions

VARIABLES V2,                   \* lifecycle state of every object
          V3,                   \* the objects the user has asked for
          V1                    \* the objects whose metadata has been deleted

vars == <<V2, V3, V1>>

-----------------------------------------------------------------------------
(***************************************************************************)
(* The lifecycle states.  An object is unknown until it is registered; a    *)
(* registered object either completes with data or aborts without data; the *)
(* data of a completed object can afterwards be purged.                     *)
(***************************************************************************)

O13 == "unknown"
O12 == "registered"
O9  == "completed"
O8  == "aborted"
O11 == "purged"

(* All allowed states, and the state sets used as guards below. *)
O7  == {O13, O12, O9, O8, O11}      \* every allowed object state
O10 == {O12, O9, O8}                \* states from which an object is targetable
O14 == {O12, O8, O11}               \* states whose metadata may be deleted
O15 == {O9, O8, O11}                \* settled states of a target

(* The derived sets of objects that are in each of the lifecycle states,    *)
(* and the set of objects that still have metadata.                         *)
O24 == {o \in Object : V2[o] = O13}
O21 == {o \in Object : V2[o] = O12}
O2  == {o \in Object : V2[o] = O9}
O1  == {o \in Object : V2[o] = O8}
O19 == {o \in Object : V2[o] = O11}
O16 == Object \ V1

O23 == /\ V2 \in [Object -> O7]
       /\ V3 \subseteq Object
       /\ V1 \subseteq Object

Init == /\ V2 = [o \in Object |-> O13]
        /\ V3 = {}
        /\ V1 = {}

-----------------------------------------------------------------------------
(***************************************************************************)
(* The operations.  Each of them acts on a nonempty set O of objects.       *)
(***************************************************************************)

SetState(O, s) == [o \in Object |-> IF o \in O THEN s ELSE V2[o]]

(* Registration: unknown objects become registered. *)
A5(O) == /\ O /= {}
         /\ \A o \in O : V2[o] = O13
         /\ V2' = SetState(O, O12)
         /\ UNCHANGED <<V3, V1>>

(* Targeting is a user request for nondeleted registered, completed or      *)
(* aborted objects.                                                         *)
A6(O) == /\ O /= {}
         /\ \A o \in O : /\ o \notin V1
                         /\ V2[o] \in O10
         /\ V3' = V3 \cup O
         /\ UNCHANGED <<V2, V1>>

(* Untargeting drops nondeleted objects that are current targets. *)
A8(O) == /\ O /= {}
         /\ O \subseteq V3
         /\ \A o \in O : o \notin V1
         /\ V3' = V3 \ O
         /\ UNCHANGED <<V2, V1>>

(* Completion: the terminal outcome that produces data. *)
A2(O) == /\ O /= {}
         /\ \A o \in O : /\ o \notin V1
                         /\ V2[o] = O12
         /\ V2' = SetState(O, O9)
         /\ UNCHANGED <<V3, V1>>

(* Abort: the final outcome without data. *)
A1(O) == /\ O /= {}
         /\ \A o \in O : /\ o \notin V1
                         /\ V2[o] = O12
         /\ V2' = SetState(O, O8)
         /\ UNCHANGED <<V3, V1>>

(* Purging frees the data of completed objects but retains their metadata. *)
A4(O) == /\ O /= {}
         /\ \A o \in O : V2[o] = O9
         /\ V2' = SetState(O, O11)
         /\ UNCHANGED <<V3, V1>>

(* Deletion removes the metadata of registered, aborted or purged objects.  *)
(* A registered object that is targeted must not be deleted.  Deletion      *)
(* resets neither the lifecycle state nor the target membership.            *)
A3(O) == /\ O /= {}
         /\ \A o \in O : /\ V2[o] \in O14
                         /\ V2[o] = O12 => o \notin V3
         /\ V1' = V1 \cup O
         /\ UNCHANGED <<V2, V3>>

(* Enabled once every target has settled. *)
A7 == /\ \A o \in V3 : V2[o] \in O15
      /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object : \/ A5(O)
                                    \/ A6(O)
                                    \/ A8(O)
                                    \/ A2(O)
                                    \/ A1(O)
                                    \/ A4(O)
                                    \/ A3(O)
        \/ A7

(* A targeted object eventually completes or aborts. *)
O6 == \A o \in Object : /\ WF_vars(o \in V3 /\ A2({o}))
                        /\ WF_vars(o \in V3 /\ A1({o}))

Spec == Init /\ [][Next]_vars /\ O6

-----------------------------------------------------------------------------
(***************************************************************************)
(* Properties.                                                              *)
(***************************************************************************)

(* A deleted object is not unknown. *)
O5 == \A o \in V1 : V2[o] /= O13

(* A registered object that is targeted keeps its metadata. *)
O22 == \A o \in V3 : V2[o] = O12 => o \notin V1

(* Metadata is deleted only in the registered, aborted or purged states;    *)
(* in particular, the data of a completed object is never deleted without a *)
(* preceding purge.                                                         *)
O3 == \A o \in V1 : /\ V2[o] \in O14
                    /\ V2[o] /= O9

(* Abort and purge are permanent. *)
O17 == \A o \in Object : [](V2[o] = O8 => [](V2[o] = O8))
O18 == \A o \in Object : [](V2[o] = O11 => [](V2[o] = O11))

(* Deletion changes neither the lifecycle state nor the target membership   *)
(* of a deleted object.                                                     *)
O4 == [][ \A o \in V1 : /\ V2'[o] = V2[o]
                        /\ (o \in V3' <=> o \in V3) ]_vars

-----------------------------------------------------------------------------
(***************************************************************************)
(* Refinement: projecting purged objects onto completed ones yields a       *)
(* behavior of level 2.                                                     *)
(***************************************************************************)

O25 == [o \in Object |-> IF V2[o] = O11 THEN O9 ELSE V2[o]]

L2 == INSTANCE Level2 WITH state <- O25, targets <- V3

O20 == L2!Spec
=============================================================================
