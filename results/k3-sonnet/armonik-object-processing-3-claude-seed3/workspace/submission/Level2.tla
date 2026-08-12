---------------------------- MODULE Level2 ----------------------------
(* The exact level-2 object-lifecycle specification: level 3 minus its   *)
(* purge and delete behavior. Used only as a refinement target for       *)
(* Solution's O20 property; not itself part of the observable interface. *)
EXTENDS Naturals, FiniteSets

CONSTANT Object

VARIABLES V2, V3

vars == <<V2, V3>>

LUnknown == "Unknown"
LRegistered == "Registered"
LCompleted == "Completed"
LAborted == "Aborted"

States == {LUnknown, LRegistered, LCompleted, LAborted}

TypeOK == /\ V2 \in [Object -> States]
          /\ V3 \subseteq Object

Init == /\ V2 = [o \in Object |-> LUnknown]
        /\ V3 = {}

B5(O) == /\ O # {} /\ O \subseteq Object
         /\ \A o \in O : V2[o] = LUnknown
         /\ V2' = [o \in Object |-> IF o \in O THEN LRegistered ELSE V2[o]]
         /\ UNCHANGED V3

B6(O) == /\ O # {} /\ O \subseteq Object
         /\ \A o \in O : V2[o] \in {LRegistered, LCompleted, LAborted}
         /\ V3' = V3 \cup O
         /\ UNCHANGED V2

B8(O) == /\ O # {} /\ O \subseteq Object
         /\ \A o \in O : o \in V3
         /\ V3' = V3 \ O
         /\ UNCHANGED V2

B2(O) == /\ O # {} /\ O \subseteq Object
         /\ \A o \in O : V2[o] = LRegistered
         /\ V2' = [o \in Object |-> IF o \in O THEN LCompleted ELSE V2[o]]
         /\ UNCHANGED V3

B1(O) == /\ O # {} /\ O \subseteq Object
         /\ \A o \in O : V2[o] = LRegistered
         /\ V2' = [o \in Object |-> IF o \in O THEN LAborted ELSE V2[o]]
         /\ UNCHANGED V3

B7 == /\ \A o \in V3 : V2[o] \in {LCompleted, LAborted}
      /\ V3' = {}
      /\ UNCHANGED V2

Next == \/ \E O \in (SUBSET Object) \ {{}} : B5(O) \/ B6(O) \/ B8(O) \/ B2(O) \/ B1(O)
        \/ B7

Fairness == \A o \in Object : /\ WF_vars(B2({o}) /\ o \in V3)
                               /\ WF_vars(B1({o}) /\ o \in V3)

Spec == Init /\ [][Next]_vars /\ Fairness

=============================================================================
