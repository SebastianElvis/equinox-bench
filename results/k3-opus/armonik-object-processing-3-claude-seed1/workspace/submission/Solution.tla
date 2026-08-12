-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Level 3 of the object lifecycle of a distributed scheduler.             *)
(*                                                                         *)
(* Level 3 extends level 2 (registration, targeting, completion, abort)    *)
(* with two administrative operations:                                     *)
(*                                                                         *)
(*   - purging, which frees the data of a completed object but keeps its   *)
(*     metadata, and                                                       *)
(*   - deletion, which drops the metadata of an object.                    *)
(*                                                                         *)
(* There are no messages: every operation is atomic and acts on a          *)
(* nonempty set of objects at once.                                        *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANT Object

(* A set is denumerable when it can be injected into the naturals.  The    *)
(* model checker replaces this operator by IsFiniteSet.                    *)
IsDenumerableSet(S) == \E f \in [S -> Nat] : \A a, b \in S : f[a] = f[b] => a = b

OP3Assumptions == IsDenumerableSet(Object)

ASSUME OP3Assumptions

(***************************************************************************)
(* Lifecycle states.                                                       *)
(*                                                                         *)
(*   O13 unknown     - the scheduler knows nothing about the object        *)
(*   O12 registered  - metadata exists, no terminal outcome yet            *)
(*   O9  completed   - the data of the object is available                 *)
(*   O8  aborted     - final outcome without data                          *)
(*   O11 purged      - the data was freed, the metadata is retained        *)
(***************************************************************************)
O13 == "unknown"
O12 == "registered"
O9  == "completed"
O8  == "aborted"
O11 == "purged"

O10 == {O13, O12, O9, O8, O11}

VARIABLES
    V2,     \* the lifecycle state of every object
    V3,     \* the objects targeted by the user
    V1      \* the objects whose metadata was deleted

vars == <<V2, V3, V1>>

(***************************************************************************)
(* The objects in each lifecycle state.                                    *)
(***************************************************************************)
O24 == {o \in Object : V2[o] = O13}     \* unknown objects
O21 == {o \in Object : V2[o] = O12}     \* registered objects
O2  == {o \in Object : V2[o] = O9}      \* completed objects
O1  == {o \in Object : V2[o] = O8}      \* aborted objects
O19 == {o \in Object : V2[o] = O11}     \* purged objects

O23 == /\ V2 \in [Object -> O10]
       /\ V3 \subseteq Object
       /\ V1 \subseteq Object

Init == /\ V2 = [o \in Object |-> O13]
        /\ V3 = {}
        /\ V1 = {}

(***************************************************************************)
(* Transitions.                                                            *)
(***************************************************************************)

(* Registration: unknown objects become registered. *)
A5(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V2[o] = O13
         /\ V2' = [o \in Object |-> IF o \in O THEN O12 ELSE V2[o]]
         /\ UNCHANGED <<V3, V1>>

(* Targeting: the user asks for registered, completed or aborted objects
   whose metadata still exists. *)
A6(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : /\ o \notin V1
                         /\ V2[o] \in {O12, O9, O8}
         /\ V3' = V3 \cup O
         /\ UNCHANGED <<V2, V1>>

(* Untargeting: the user drops current targets whose metadata still exists. *)
A8(O) == /\ O # {}
         /\ O \subseteq V3
         /\ \A o \in O : o \notin V1
         /\ V3' = V3 \ O
         /\ UNCHANGED <<V2, V1>>

(* Completion: a registered object obtains its data. *)
A2(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : /\ o \notin V1
                         /\ V2[o] = O12
         /\ V2' = [o \in Object |-> IF o \in O THEN O9 ELSE V2[o]]
         /\ UNCHANGED <<V3, V1>>

(* Abort: a registered object ends without data. *)
A1(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : /\ o \notin V1
                         /\ V2[o] = O12
         /\ V2' = [o \in Object |-> IF o \in O THEN O8 ELSE V2[o]]
         /\ UNCHANGED <<V3, V1>>

(* Purge: the data of a completed object is freed, its metadata remains. *)
A4(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V2[o] = O9
         /\ V2' = [o \in Object |-> IF o \in O THEN O11 ELSE V2[o]]
         /\ UNCHANGED <<V3, V1>>

(* Deletion: the metadata of a registered, aborted or purged object is
   dropped.  A registered object that is targeted must not be deleted.
   Deletion changes neither the lifecycle state nor the target set. *)
A3(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : /\ V2[o] \in {O12, O8, O11}
                         /\ V2[o] = O12 => o \notin V3
         /\ V1' = V1 \cup O
         /\ UNCHANGED <<V2, V3>>

(* Every target has reached a terminal outcome. *)
A7 == /\ \A o \in V3 : V2[o] \in {O9, O8, O11}
      /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object :
              \/ A5(O)
              \/ A6(O)
              \/ A8(O)
              \/ A2(O)
              \/ A1(O)
              \/ A4(O)
              \/ A3(O)
        \/ A7

(* Weak fairness of the completion and of the abort of every single
   targeted object.  Purge and delete are not required to happen. *)
O6 == \A o \in Object : /\ WF_vars(o \in V3 /\ A2({o}))
                        /\ WF_vars(o \in V3 /\ A1({o}))

Spec == Init /\ [][Next]_vars /\ O6

(***************************************************************************)
(* Invariants.                                                             *)
(***************************************************************************)

(* A deleted object is not unknown. *)
O5 == \A o \in V1 : V2[o] # O13

(* A registered object that is targeted keeps its metadata. *)
O22 == \A o \in Object : (V2[o] = O12 /\ o \in V3) => o \notin V1

(* Metadata is dropped only for registered, aborted or purged objects;
   the metadata of a completed object is never dropped. *)
O3 == \A o \in V1 : V2[o] \in {O12, O8, O11}

(***************************************************************************)
(* Temporal properties.                                                    *)
(***************************************************************************)

(* An aborted object stays aborted. *)
O17 == \A o \in Object : [](V2[o] = O8 => [](V2[o] = O8))

(* A purged object stays purged. *)
O18 == \A o \in Object : [](V2[o] = O11 => [](V2[o] = O11))

(* The lifecycle state and the target membership of a deleted object never
   change again. *)
O4 == [][\A o \in V1 : /\ V2'[o] = V2[o]
                       /\ (o \in V3') <=> (o \in V3)]_vars

(***************************************************************************)
(* Refinement of level 2.                                                  *)
(*                                                                         *)
(* Level 2 has no purged state and no deleted objects.  Projecting a       *)
(* purged object to a completed one and forgetting the deleted set yields  *)
(* a behavior of the level 2 specification.                                *)
(***************************************************************************)
O25 == [o \in Object |-> IF V2[o] = O11 THEN O9 ELSE V2[o]]

(* The variables of level 2 under the projection. *)
O7 == <<O25, V3>>

(* The level 2 initial predicate. *)
O14 == /\ O25 = [o \in Object |-> O13]
       /\ V3 = {}

(* The level 2 next-state relation. *)
O15 ==
  LET P == O25
      Q == O25'
  IN \/ \E O \in SUBSET Object :
            \* registration
            \/ /\ O # {}
               /\ \A o \in O : P[o] = O13
               /\ Q = [o \in Object |-> IF o \in O THEN O12 ELSE P[o]]
               /\ V3' = V3
            \* targeting
            \/ /\ O # {}
               /\ \A o \in O : P[o] \in {O12, O9, O8}
               /\ V3' = V3 \cup O
               /\ Q = P
            \* untargeting
            \/ /\ O # {}
               /\ O \subseteq V3
               /\ V3' = V3 \ O
               /\ Q = P
            \* completion
            \/ /\ O # {}
               /\ \A o \in O : P[o] = O12
               /\ Q = [o \in Object |-> IF o \in O THEN O9 ELSE P[o]]
               /\ V3' = V3
            \* abort
            \/ /\ O # {}
               /\ \A o \in O : P[o] = O12
               /\ Q = [o \in Object |-> IF o \in O THEN O8 ELSE P[o]]
               /\ V3' = V3
     \* every target has a terminal outcome
     \/ /\ \A o \in V3 : P[o] \in {O9, O8}
        /\ Q = P
        /\ V3' = V3

(* The level 2 fairness condition: weak fairness of the level 2 completion
   and of the level 2 abort of every single targeted object.  The two
   conjuncts are the expansion

       WF_O7(A)  ==  []<>(~ENABLED <<A>>_O7) \/ []<>(<<A>>_O7)

   of weak fairness, where the level 2 completion (resp. abort) of a single
   object o is enabled exactly when o is targeted and its projected state is
   registered.  Expanding ENABLED by hand keeps the condition checkable: the
   projection O25 is not a state variable. *)
O16 ==
  LET L2Enabled(o) == o \in V3 /\ O25[o] = O12
  IN \A o \in Object :
       /\ \/ []<>(~L2Enabled(o))
          \/ []<>(<< /\ L2Enabled(o)
                     /\ O25' = [x \in Object |-> IF x = o THEN O9 ELSE O25[x]]
                     /\ V3' = V3 >>_O7)
       /\ \/ []<>(~L2Enabled(o))
          \/ []<>(<< /\ L2Enabled(o)
                     /\ O25' = [x \in Object |-> IF x = o THEN O8 ELSE O25[x]]
                     /\ V3' = V3 >>_O7)

(* The projected behavior satisfies the level 2 specification. *)
O20 == O14 /\ [][O15]_O7 /\ O16
=================================================================================
