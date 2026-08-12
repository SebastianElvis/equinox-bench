-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Base object lifecycle of a distributed scheduler.                       *)
(*                                                                         *)
(* Every object identifier of the denumerable set `Object' carries one     *)
(* lifecycle state: it is unknown (O12) until it is registered (O11), and  *)
(* a registered object may become finalized (O9).  Independently of the    *)
(* lifecycle, a user may target an existing (registered or finalized)      *)
(* object, which is a request that the object eventually be finalized, and *)
(* may drop that request again.  There are no messages: every operation    *)
(* atomically handles a nonempty set of objects.  This level of the model  *)
(* abstracts away from failures, retries, deletion and object contents,    *)
(* and from whether a finalization succeeds or aborts.                     *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANT Object

(***************************************************************************)
(* `Object' is denumerable.  The finite evaluation replaces this test by   *)
(* IsFiniteSet through a configuration override.                           *)
(***************************************************************************)
IsDenumerableSet(S) ==
    \E f \in [S -> Nat] : \A a, b \in S : f[a] = f[b] => a = b

OP1Assumptions == IsDenumerableSet(Object)

ASSUME OP1Assumptions

(***************************************************************************)
(* The allowed lifecycle states.                                           *)
(***************************************************************************)
O12 == "unknown"                 \* the object is not known to the scheduler
O11 == "registered"              \* the object exists and is not finalized
O9  == "finalized"               \* the object has been finalized

O13 == {O12, O11, O9}            \* the set of allowed lifecycle states

VARIABLES
    V1,                          \* V1[o] is the lifecycle state of object o
    V2                           \* the set of currently targeted objects

vars == <<V1, V2>>

(***************************************************************************)
(* The derived sets of objects in each lifecycle state.                    *)
(***************************************************************************)
O21 == {o \in Object : V1[o] = O12}     \* the unknown objects
O18 == {o \in Object : V1[o] = O11}     \* the registered objects
O6  == {o \in Object : V1[o] = O9}      \* the finalized objects

(***************************************************************************)
(* Auxiliary derived sets and predicates.  They abbreviate expressions used *)
(* below and never constrain a step by themselves.                          *)
(***************************************************************************)
O7  == O18 \cup O6               \* the existing (registered or finalized) objects
O8  == Object \ V2               \* the objects that are not targeted
O14 == V2 \cap O6                \* the targeted objects that are finalized
O10 == V2 \ O6                   \* the targeted objects still to be finalized
O1  == V2 \subseteq O6           \* every target is finalized
O15 == V1 \in [Object -> O13]    \* V1 maps every object to an allowed state

(***************************************************************************)
(* The type invariant: V1 maps every object to one allowed lifecycle state  *)
(* and V2 is a subset of Object.                                           *)
(***************************************************************************)
O20 == /\ O15
       /\ V2 \subseteq Object

(***************************************************************************)
(* Initially every object is unknown and nothing is targeted.              *)
(***************************************************************************)
Init == /\ V1 = [o \in Object |-> O12]
        /\ V2 = {}

(***************************************************************************)
(* A2(O): the unknown objects of the nonempty set O become registered.     *)
(***************************************************************************)
A2(O) == /\ O # {}
         /\ O \subseteq O21
         /\ V1' = [o \in Object |-> IF o \in O THEN O11 ELSE V1[o]]
         /\ UNCHANGED V2

(***************************************************************************)
(* A3(O): the existing objects of the nonempty set O are targeted, that is *)
(* the user requests that they eventually be finalized.                    *)
(***************************************************************************)
A3(O) == /\ O # {}
         /\ O \subseteq O7
         /\ V2' = V2 \cup O
         /\ UNCHANGED V1

(***************************************************************************)
(* A5(O): the currently targeted objects of the nonempty set O are no      *)
(* longer targeted.                                                        *)
(***************************************************************************)
A5(O) == /\ O # {}
         /\ O \subseteq V2
         /\ V2' = V2 \ O
         /\ UNCHANGED V1

(***************************************************************************)
(* A1(O): the registered objects of the nonempty set O become finalized.   *)
(***************************************************************************)
A1(O) == /\ O # {}
         /\ O \subseteq O18
         /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
         /\ UNCHANGED V2

(***************************************************************************)
(* A4: the terminating action, enabled once every target is finalized.     *)
(***************************************************************************)
A4 == /\ O1
      /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object : \/ A2(O)
                                    \/ A3(O)
                                    \/ A5(O)
                                    \/ A1(O)
        \/ A4

(***************************************************************************)
(* For each object, the singleton finalization action is weakly fair while *)
(* that object is targeted.                                                *)
(***************************************************************************)
O5 == \A o \in Object : WF_vars(A1({o}) /\ o \in V2)

Spec == Init /\ [][Next]_vars /\ O5

(***************************************************************************)
(* Safety properties.                                                      *)
(***************************************************************************)

\* No unknown object is targeted.
O19 == \A o \in V2 : V1[o] # O12

\* Finalization is permanent.
O16 == [][\A o \in Object : V1[o] = O9 => V1'[o] = O9]_vars

\* Registration is permanent, too: a registered object never becomes unknown.
O17 == [][\A o \in Object : V1[o] = O11 => V1'[o] \in {O11, O9}]_vars

(***************************************************************************)
(* Liveness properties.                                                    *)
(***************************************************************************)

\* An object that eventually remains targeted eventually finalizes.
O3 == \A o \in Object : <>[](o \in V2) => <>(V1[o] = O9)

\* Every targeted object eventually finalizes or leaves the target set.
O4 == \A o \in Object : (o \in V2) ~> (V1[o] = O9 \/ o \notin V2)

\* Nothing is left to do: no target still awaits its finalization.
O2 == O10 = {}

================================================================================
