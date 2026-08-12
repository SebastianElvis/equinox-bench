---------------------------- MODULE Solution ----------------------------
(* Level 3 of a distributed scheduler's object lifecycle.               *)
(* Adds purge (data freed, metadata kept) and delete (metadata removed) *)
(* on top of the level 2 register / target / complete / abort model.    *)

EXTENDS Naturals, FiniteSets

CONSTANTS
    Object,
    IsDenumerableSet(_)

VARIABLES V2, V3, V1

vars == <<V2, V3, V1>>

OP3Assumptions == IsDenumerableSet(Object)

ASSUME OP3Assumptions

-----------------------------------------------------------------------------
(* Allowed lifecycle states. *)

O13 == "O13"  \* unknown
O12 == "O12"  \* registered
O9  == "O9"   \* completed
O8  == "O8"   \* aborted
O11 == "O11"  \* purged

States == {O13, O12, O9, O8, O11}

-----------------------------------------------------------------------------
(* Derived sets, paired positionally with the states above. *)

O24 == {o \in Object : V2[o] = O13}  \* unknown objects
O21 == {o \in Object : V2[o] = O12}  \* registered objects
O2  == {o \in Object : V2[o] = O9}   \* completed objects
O1  == {o \in Object : V2[o] = O8}   \* aborted objects
O19 == {o \in Object : V2[o] = O11}  \* purged objects

-----------------------------------------------------------------------------
(* TypeOK. *)

O23 == /\ V2 \in [Object -> States]
       /\ V3 \subseteq Object
       /\ V1 \subseteq Object

-----------------------------------------------------------------------------
(* Initial state: every object unknown, no targets, nothing deleted. *)

Init == /\ V2 = [o \in Object |-> O13]
        /\ V3 = {}
        /\ V1 = {}

-----------------------------------------------------------------------------
(* Transitions. *)

A5(O) == /\ O # {} /\ O \subseteq Object
         /\ O \subseteq O24
         /\ V2' = [o \in Object |-> IF o \in O THEN O12 ELSE V2[o]]
         /\ UNCHANGED <<V3, V1>>

A6(O) == /\ O # {} /\ O \subseteq Object
         /\ O \subseteq {o \in Object : o \notin V1 /\ V2[o] \in {O12, O9, O8}}
         /\ V3' = V3 \cup O
         /\ UNCHANGED <<V2, V1>>

A8(O) == /\ O # {} /\ O \subseteq Object
         /\ O \subseteq {o \in V3 : o \notin V1}
         /\ V3' = V3 \ O
         /\ UNCHANGED <<V2, V1>>

A2(O) == /\ O # {} /\ O \subseteq Object
         /\ O \subseteq {o \in Object : o \notin V1 /\ V2[o] = O12 /\ o \in V3}
         /\ V2' = [o \in Object |-> IF o \in O THEN O9 ELSE V2[o]]
         /\ UNCHANGED <<V3, V1>>

A1(O) == /\ O # {} /\ O \subseteq Object
         /\ O \subseteq {o \in Object : o \notin V1 /\ V2[o] = O12 /\ o \in V3}
         /\ V2' = [o \in Object |-> IF o \in O THEN O8 ELSE V2[o]]
         /\ UNCHANGED <<V3, V1>>

A4(O) == /\ O # {} /\ O \subseteq Object
         /\ O \subseteq {o \in Object : V2[o] = O9}
         /\ V2' = [o \in Object |-> IF o \in O THEN O11 ELSE V2[o]]
         /\ UNCHANGED <<V3, V1>>

A3(O) == /\ O # {} /\ O \subseteq Object
         /\ O \subseteq {o \in Object : V2[o] \in {O12, O8, O11}}
         /\ \A o \in O : ~(V2[o] = O12 /\ o \in V3)
         /\ V1' = V1 \cup O
         /\ UNCHANGED <<V2, V3>>

A7 == /\ V3 \subseteq {o \in Object : V2[o] \in {O9, O8, O11}}
      /\ UNCHANGED vars

Next == \/ \E O \in (SUBSET Object) \ {{}} :
             \/ A5(O) \/ A6(O) \/ A8(O) \/ A2(O) \/ A1(O) \/ A4(O) \/ A3(O)
        \/ A7

-----------------------------------------------------------------------------
(* Fairness: weakly fair singleton completion and abort while targeted;   *)
(* purge and delete are left unfair.                                      *)

O6 == \A o \in Object : WF_vars(A2({o})) /\ WF_vars(A1({o}))

Spec == Init /\ [][Next]_vars /\ O6

-----------------------------------------------------------------------------
(* Properties. *)

O5 == \A o \in V1 : V2[o] # O13

O22 == \A o \in Object : (V2[o] = O12 /\ o \in V3) => o \notin V1

O3 == \A o \in V1 : V2[o] \in {O12, O8, O11}

O17 == \A o \in Object : [](V2[o] = O9 => [](V2[o] \in {O9, O11}))

O18 == \A o \in Object : [](V2[o] = O8 => [](V2[o] = O8))

O4Step == \A o \in V1 : /\ V2'[o] = V2[o]
                         /\ (o \in V3') <=> (o \in V3)

O4 == [][O4Step]_vars

-----------------------------------------------------------------------------
(* O25 projects purged back to completed; O20 checks that the projected  *)
(* behavior satisfies the exact level 2 specification.                   *)

O25 == [o \in Object |-> IF V2[o] = O11 THEN O9 ELSE V2[o]]
O25P == [o \in Object |-> IF V2'[o] = O11 THEN O9 ELSE V2'[o]]

L2Init == /\ O25 = [o \in Object |-> O13]
          /\ V3 = {}

L2A5(S) == /\ S # {} /\ S \subseteq Object
           /\ S \subseteq {o \in Object : O25[o] = O13}
           /\ O25P = [o \in Object |-> IF o \in S THEN O12 ELSE O25[o]]
           /\ V3' = V3

L2A6(S) == /\ S # {} /\ S \subseteq Object
           /\ S \subseteq {o \in Object : O25[o] \in {O12, O9, O8}}
           /\ V3' = V3 \cup S
           /\ O25P = O25

L2A8(S) == /\ S # {} /\ S \subseteq Object
           /\ S \subseteq V3
           /\ V3' = V3 \ S
           /\ O25P = O25

L2A2(S) == /\ S # {} /\ S \subseteq Object
           /\ S \subseteq {o \in Object : O25[o] = O12 /\ o \in V3}
           /\ O25P = [o \in Object |-> IF o \in S THEN O9 ELSE O25[o]]
           /\ V3' = V3

L2A1(S) == /\ S # {} /\ S \subseteq Object
           /\ S \subseteq {o \in Object : O25[o] = O12 /\ o \in V3}
           /\ O25P = [o \in Object |-> IF o \in S THEN O8 ELSE O25[o]]
           /\ V3' = V3

L2A7 == /\ V3 \subseteq {o \in Object : O25[o] \in {O9, O8}}
        /\ O25P = O25
        /\ V3' = V3

L2Next == \/ \E S \in (SUBSET Object) \ {{}} :
               \/ L2A5(S) \/ L2A6(S) \/ L2A8(S) \/ L2A2(S) \/ L2A1(S)
          \/ L2A7

L2Fairness == O6

L2Spec == L2Init /\ [][L2Next]_<<O25, V3>> /\ L2Fairness

O20 == L2Spec

=============================================================================
