-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Level 3 of the object lifecycle of a distributed scheduler.             *)
(*                                                                         *)
(* Every object of the denumerable set `Object' carries a lifecycle state  *)
(* (V2), may be requested by the user (the target set V3) and may have its *)
(* metadata removed (the deleted set V1).  Level 3 adds purging (data is   *)
(* freed, metadata is retained) and deletion (metadata is removed) to the  *)
(* level 2 lifecycle; the projection that maps purged back to completed    *)
(* refines the level 2 specification.                                      *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

OP3Assumptions == IsDenumerableSet(Object)

ASSUME OP3Assumptions

(***************************************************************************)
(* The allowed lifecycle states.                                           *)
(*                                                                         *)
(*   O13 : the object is unknown to the scheduler,                         *)
(*   O12 : the object is registered but has no outcome yet,                *)
(*   O9  : the object completed and its data is available,                 *)
(*   O8  : the object aborted, a final outcome without data,               *)
(*   O11 : the object was purged, its data is gone, metadata remains.      *)
(***************************************************************************)
O13 == "unknown"
O12 == "registered"
O9  == "completed"
O8  == "aborted"
O11 == "purged"

O16 == {O13, O12, O9, O8, O11}

VARIABLES
    V2,     \* V2[o] is the lifecycle state of object o
    V3,     \* the set of objects targeted by the user
    V1      \* the set of objects whose metadata was deleted

vars == <<V2, V3, V1>>

(***************************************************************************)
(* Derived sets.                                                           *)
(***************************************************************************)
O24 == {o \in Object : V2[o] = O13}      \* unknown objects
O21 == {o \in Object : V2[o] = O12}      \* registered objects
O2  == {o \in Object : V2[o] = O9}       \* completed objects
O1  == {o \in Object : V2[o] = O8}       \* aborted objects
O19 == {o \in Object : V2[o] = O11}      \* purged objects

O7  == Object \ V1                       \* objects whose metadata survives
O10 == O2 \cup O1 \cup O19               \* objects with a final outcome
O14 == V3 \subseteq O10                  \* every target reached its outcome

O23 == /\ V2 \in [Object -> O16]
       /\ V3 \subseteq Object
       /\ V1 \subseteq Object

Init == /\ V2 = [o \in Object |-> O13]
        /\ V3 = {}
        /\ V1 = {}

(***************************************************************************)
(* Setting the lifecycle state of a whole set of objects at once.          *)
(***************************************************************************)
Assign(O, s) == [o \in Object |-> IF o \in O THEN s ELSE V2[o]]

(***************************************************************************)
(* Transitions.  Each of them acts atomically on a nonempty set of         *)
(* objects.                                                                *)
(***************************************************************************)

\* The scheduler learns about a set of so far unknown objects.
A5(O) == /\ O # {}
         /\ O \subseteq O24
         /\ V2' = Assign(O, O12)
         /\ UNCHANGED <<V3, V1>>

\* The user targets objects that still have their metadata and their data.
A6(O) == /\ O # {}
         /\ O \cap V1 = {}
         /\ \A o \in O : V2[o] \in {O12, O9, O8}
         /\ V3' = V3 \cup O
         /\ UNCHANGED <<V2, V1>>

\* The user drops objects from the target set.
A8(O) == /\ O # {}
         /\ O \subseteq V3
         /\ O \cap V1 = {}
         /\ V3' = V3 \ O
         /\ UNCHANGED <<V2, V1>>

\* Registered objects complete and their data becomes available.
A2(O) == /\ O # {}
         /\ O \cap V1 = {}
         /\ O \subseteq O21
         /\ V2' = Assign(O, O9)
         /\ UNCHANGED <<V3, V1>>

\* Registered objects abort, the final outcome without data.
A1(O) == /\ O # {}
         /\ O \cap V1 = {}
         /\ O \subseteq O21
         /\ V2' = Assign(O, O8)
         /\ UNCHANGED <<V3, V1>>

\* The data of completed objects is freed, the metadata is kept.
A4(O) == /\ O # {}
         /\ O \subseteq O2
         /\ V2' = Assign(O, O11)
         /\ UNCHANGED <<V3, V1>>

\* The metadata of objects without live data is removed.  A registered
\* object that is targeted must not be deleted; neither the lifecycle
\* state nor the target set is touched.
A3(O) == /\ O # {}
         /\ \A o \in O : /\ V2[o] \in {O12, O8, O11}
                         /\ V2[o] = O12 => o \notin V3
         /\ V1' = V1 \cup O
         /\ UNCHANGED <<V2, V3>>

\* Every target reached a final outcome, so the scheduler may idle.
A7 == /\ O14
      /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object : \/ A5(O)
                                    \/ A6(O)
                                    \/ A8(O)
                                    \/ A2(O)
                                    \/ A1(O)
                                    \/ A4(O)
                                    \/ A3(O)
        \/ A7

(***************************************************************************)
(* A targeted object must eventually reach one of its two data outcomes.   *)
(***************************************************************************)
O6 == \A o \in Object : /\ WF_vars(o \in V3 /\ A2({o}))
                        /\ WF_vars(o \in V3 /\ A1({o}))

Spec == Init /\ [][Next]_vars /\ O6

(***************************************************************************)
(* Safety properties.                                                      *)
(***************************************************************************)

\* A deleted object is never unknown.
O5 == \A o \in V1 : V2[o] # O13

\* A targeted registered object is protected against deletion.
O22 == \A o \in V3 : V2[o] = O12 => o \notin V1

\* Only registered, aborted and purged objects may be deleted; in
\* particular a completed object still owns its data and is not deleted.
O3 == /\ \A o \in V1 : V2[o] \in {O12, O8, O11}
      /\ V1 \cap O2 = {}

\* Abort is final.
O17 == [][\A o \in Object : V2[o] = O8 => V2'[o] = O8]_vars

\* Purging is final.
O18 == [][\A o \in Object : V2[o] = O11 => V2'[o] = O11]_vars

\* A deleted object keeps its lifecycle state and its target membership.
O4 == [][\A o \in V1 : /\ V2'[o] = V2[o]
                       /\ (o \in V3 <=> o \in V3')]_vars

\* A registered target does not stay registered and targeted forever.
O15 == \A o \in Object :
          (o \in V3 /\ V2[o] = O12) ~> (V2[o] # O12 \/ o \notin V3)

(***************************************************************************)
(* Refinement of level 2: purged objects are seen as completed ones.       *)
(***************************************************************************)
O25 == [o \in Object |-> IF V2[o] = O11 THEN O9 ELSE V2[o]]

---------------------------------------------------------------------------
(***************************************************************************)
(* The level 2 specification, verbatim: no purging, no deletion.           *)
(***************************************************************************)
--------------------------------- MODULE Level2 ---------------------------------
VARIABLES st, tg

lvars == <<st, tg>>

LUnknown    == {o \in Object : st[o] = O13}
LRegistered == {o \in Object : st[o] = O12}
LCompleted  == {o \in Object : st[o] = O9}
LAborted    == {o \in Object : st[o] = O8}
LDone       == LCompleted \cup LAborted

LTypeOK == /\ st \in [Object -> {O13, O12, O9, O8}]
           /\ tg \subseteq Object

LInit == /\ st = [o \in Object |-> O13]
         /\ tg = {}

LAssign(O, s) == [o \in Object |-> IF o \in O THEN s ELSE st[o]]

LRegister(O) == /\ O # {}
                /\ O \subseteq LUnknown
                /\ st' = LAssign(O, O12)
                /\ tg' = tg

LTarget(O) == /\ O # {}
              /\ \A o \in O : st[o] \in {O12, O9, O8}
              /\ tg' = tg \cup O
              /\ st' = st

LUntarget(O) == /\ O # {}
                /\ O \subseteq tg
                /\ tg' = tg \ O
                /\ st' = st

LComplete(O) == /\ O # {}
                /\ O \subseteq LRegistered
                /\ st' = LAssign(O, O9)
                /\ tg' = tg

LAbort(O) == /\ O # {}
             /\ O \subseteq LRegistered
             /\ st' = LAssign(O, O8)
             /\ tg' = tg

LIdle == /\ tg \subseteq LDone
         /\ UNCHANGED lvars

LNext == \/ \E O \in SUBSET Object : \/ LRegister(O)
                                     \/ LTarget(O)
                                     \/ LUntarget(O)
                                     \/ LComplete(O)
                                     \/ LAbort(O)
         \/ LIdle

LFairness == \A o \in Object : /\ WF_lvars(o \in tg /\ LComplete({o}))
                               /\ WF_lvars(o \in tg /\ LAbort({o}))

LSpec == LInit /\ [][LNext]_lvars /\ LFairness
=============================================================================

L2 == INSTANCE Level2 WITH st <- O25, tg <- V3

O20 == L2!LSpec
=============================================================================
