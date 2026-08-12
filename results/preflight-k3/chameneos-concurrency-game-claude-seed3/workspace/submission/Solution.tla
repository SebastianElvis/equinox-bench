-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* The Chameneos concurrency game.                                         *)
(*                                                                         *)
(* M creatures, each carrying one of three colours and a personal meeting  *)
(* count, repeatedly enter a meeting place that holds at most one waiting  *)
(* creature.  When a creature meets a waiting one, both take the           *)
(* complement of their two colours and both count the meeting.  After N    *)
(* pairwise meetings have completed, creatures that reach the (empty)      *)
(* meeting place fade instead of waiting.                                  *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS N,    \* the exact number of pairwise meetings to be completed
          M     \* the number of creatures

ASSUME NAssumption == N \in Nat \ {0}
ASSUME MAssumption == M \in Nat \ {0}

VARIABLES
    V1,         \* creature id |-> [color |-> ..., meetings |-> ...]
    V2,         \* the creature waiting in the meeting place, or O6
    V3          \* number of completed pairwise meetings

vars == <<V1, V2, V3>>

(***************************************************************************)
(* O7(f, S) sums the finite function f over the finite set S.              *)
(***************************************************************************)
RECURSIVE O7(_, _)
O7(f, S) == IF S = {}
              THEN 0
              ELSE LET x == CHOOSE y \in S : TRUE
                   IN  f[x] + O7(f, S \ {x})

(***************************************************************************)
(* The three ordinary colours.                                             *)
(***************************************************************************)
O2 == {"blue", "red", "yellow"}

(***************************************************************************)
(* The colour of a faded creature: a value outside O2.                     *)
(***************************************************************************)
Faded == "faded"

O4 == Faded

(***************************************************************************)
(* The complement of two colours: their common value when they agree, and  *)
(* otherwise the unique third ordinary colour.                             *)
(***************************************************************************)
O3(c1, c2) == IF c1 = c2
                THEN c1
                ELSE CHOOSE c \in O2 : (c # c1) /\ (c # c2)

(***************************************************************************)
(* The creature identifiers.                                               *)
(***************************************************************************)
O1 == 1..M

(***************************************************************************)
(* The marker for an empty meeting place: not a creature identifier.       *)
(***************************************************************************)
MeetingPlaceEmpty == "empty"

O6 == MeetingPlaceEmpty

(***************************************************************************)
(* Type correctness.                                                       *)
(***************************************************************************)
O9 == /\ V1 \in [O1 -> [color : O2 \cup {O4}, meetings : 0..N]]
      /\ V2 \in O1 \cup {O6}
      /\ V3 \in 0..N

(***************************************************************************)
(* Initially every creature has an arbitrary ordinary colour and has met   *)
(* nobody, the meeting place is empty and no meeting has completed.        *)
(***************************************************************************)
Init == /\ V1 \in [O1 -> {[color |-> c, meetings |-> 0] : c \in O2}]
        /\ V2 = O6
        /\ V3 = 0

(***************************************************************************)
(* The step of creature cid.                                               *)
(*                                                                         *)
(*   - while fewer than N meetings have completed, a creature that finds   *)
(*     the meeting place empty waits there;                                *)
(*   - a creature that finds another creature waiting meets it: both take  *)
(*     the complement of their colours, both count the meeting, the global *)
(*     count grows and the meeting place becomes empty again;              *)
(*   - once N meetings have completed, a creature that finds the meeting   *)
(*     place empty fades, keeping its personal count.                      *)
(***************************************************************************)
O5(cid) ==
  \/ /\ V3 < N
     /\ V2 = O6
     /\ V2' = cid
     /\ UNCHANGED <<V1, V3>>
  \/ /\ V2 # O6
     /\ V2 # cid
     /\ LET other == V2
            new == O3(V1[cid].color, V1[other].color)
        IN  V1' = [V1 EXCEPT
                     ![cid]   = [color |-> new, meetings |-> @.meetings + 1],
                     ![other] = [color |-> new, meetings |-> @.meetings + 1]]
     /\ V2' = O6
     /\ V3' = V3 + 1
  \/ /\ V3 = N
     /\ V2 = O6
     /\ V1' = [V1 EXCEPT ![cid].color = O4]
     /\ UNCHANGED <<V2, V3>>

(***************************************************************************)
(* Any creature that has not yet faded may take a step.                    *)
(***************************************************************************)
Next == \E cid \in O1 : /\ V1[cid].color # O4
                        /\ O5(cid)

Spec == Init /\ [][Next]_vars

(***************************************************************************)
(* Once the global count reaches N, the personal counts add up to 2 * N.   *)
(***************************************************************************)
O8 == (V3 = N) => O7([c \in O1 |-> V1[c].meetings], O1) = 2 * N

=============================================================================
