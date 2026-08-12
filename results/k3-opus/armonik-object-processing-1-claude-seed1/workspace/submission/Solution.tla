-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Base object lifecycle of a distributed scheduler.                       *)
(*                                                                         *)
(* Every object identifier has a lifecycle state: it is unknown (O12)      *)
(* until it is registered (O11), and a registered object may become        *)
(* finalized (O9).  Independently of that lifecycle, a user may target an  *)
(* existing object, which records the request that the object be           *)
(* finalized; a target may also be withdrawn.  There are no messages, no   *)
(* failures and no object contents at this level of abstraction, and       *)
(* nothing here says whether a finalization succeeds or aborts: it merely  *)
(* happens, atomically, for a nonempty set of objects at a time.           *)
(***************************************************************************)
EXTENDS FiniteSets, Naturals

CONSTANTS
    Object,             \* the denumerable set of object identifiers
    IsDenumerableSet(_) \* replaced by IsFiniteSet for finite model checking

VARIABLES
    V1,                 \* V1[o] is the lifecycle state of object o
    V2                  \* the set of objects targeted for finalization

vars == <<V1, V2>>

(***************************************************************************)
(* The allowed lifecycle states.                                           *)
(***************************************************************************)
O12 == "unknown"        \* the object is not known to the scheduler
O11 == "registered"     \* the object exists but is not finalized
O9  == "finalized"      \* the object has been finalized

O8 == {O12, O11, O9}    \* the set of allowed lifecycle states

OP1Assumptions == IsDenumerableSet(Object)

ASSUME OP1Assumptions

(***************************************************************************)
(* Sets derived from the lifecycle state.                                  *)
(***************************************************************************)
O21 == {o \in Object : V1[o] = O12}     \* the unknown objects
O18 == {o \in Object : V1[o] = O11}     \* the registered objects
O6  == {o \in Object : V1[o] = O9}      \* the finalized objects

O7 == Object \ O21                      \* the objects known to the scheduler
O2 == V2 \ O6                           \* targets still awaiting finalization
O1 == V2 \subseteq O6                   \* every target is finalized

(***************************************************************************)
(* Type correctness.                                                       *)
(***************************************************************************)
O10 == V1 \in [Object -> O8]
O13 == V2 \subseteq Object

O20 == /\ O10
       /\ O13

Init == /\ V1 = [o \in Object |-> O12]
        /\ V2 = {}

(***************************************************************************)
(* A2(O) registers the unknown objects O.                                  *)
(***************************************************************************)
A2(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] = O12
         /\ V1' = [o \in Object |-> IF o \in O THEN O11 ELSE V1[o]]
         /\ UNCHANGED V2

(***************************************************************************)
(* A3(O) targets the existing objects O for finalization.                  *)
(***************************************************************************)
A3(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] \in {O11, O9}
         /\ V2' = V2 \cup O
         /\ UNCHANGED V1

(***************************************************************************)
(* A5(O) withdraws the targeting of the objects O.                         *)
(***************************************************************************)
A5(O) == /\ O # {}
         /\ O \subseteq V2
         /\ V2' = V2 \ O
         /\ UNCHANGED V1

(***************************************************************************)
(* A1(O) finalizes the registered objects O.                               *)
(***************************************************************************)
A1(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] = O11
         /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
         /\ UNCHANGED V2

(***************************************************************************)
(* Once every target is finalized nothing remains to be done.              *)
(***************************************************************************)
A4 == /\ O1
      /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object : \/ A2(O)
                                    \/ A3(O)
                                    \/ A5(O)
                                    \/ A1(O)
        \/ A4

(***************************************************************************)
(* A targeted object must eventually be finalized.                         *)
(***************************************************************************)
O5 == \A o \in Object : WF_vars(o \in V2 /\ A1({o}))

Spec == Init /\ [][Next]_vars /\ O5

(***************************************************************************)
(* Safety.                                                                 *)
(***************************************************************************)
O19 == \A o \in V2 : V1[o] # O12         \* no unknown object is targeted
O15 == V2 \subseteq (O18 \cup O6)        \* targets exist in the scheduler
O14 == O21 \cup O18 \cup O6 = Object     \* the lifecycle states partition Object

O16 == [][\A o \in Object : V1[o] = O9 => V1'[o] = O9]_vars
O17 == [][\A o \in Object : V1[o] # O12 => V1'[o] # O12]_vars

(***************************************************************************)
(* Liveness.                                                               *)
(***************************************************************************)
O3 == \A o \in Object : <>[](o \in V2) => <>(V1[o] = O9)
O4 == \A o \in Object : (o \in V2) ~> (V1[o] = O9 \/ o \notin V2)

=================================================================================
