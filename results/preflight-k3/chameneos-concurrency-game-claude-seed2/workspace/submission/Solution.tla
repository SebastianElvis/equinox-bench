---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* The Chameneos concurrency game.                                         *)
(*                                                                         *)
(* M creatures, each holding one of three ordinary colors, repeatedly go   *)
(* to a meeting place that can hold at most one waiting creature.  The     *)
(* first creature to arrive waits; the second one meets it, and both adopt *)
(* the complement of their two colors and count the meeting.  After N      *)
(* pairwise meetings have completed, a creature arriving at the (empty)    *)
(* meeting place fades instead, keeping its personal meeting count.        *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS N,                  (* number of pairwise meetings to complete   *)
          M,                  (* number of creatures                       *)
          Faded,              (* color of a faded creature                 *)
          MeetingPlaceEmpty   (* value of an unoccupied meeting place      *)

VARIABLES V1,   (* creature id |-> [color |-> ..., meetings |-> ...]       *)
          V2,   (* the creature waiting at the meeting place, or empty     *)
          V3    (* number of completed pairwise meetings                   *)

(* The creature identifiers. *)
O1 == 1..M

(* The three ordinary colors. *)
O2 == {"blue", "red", "yellow"}

(* The faded color, which is not an ordinary color. *)
O4 == Faded

(* The empty meeting place, which is not a creature identifier. *)
O6 == MeetingPlaceEmpty

ASSUME /\ N \in Nat \ {0}
       /\ M \in Nat \ {0}
       /\ O4 \notin O2
       /\ O6 \notin O1

(*************************************************************************)
(* The complement of two ordinary colors: their common value when they   *)
(* agree, and otherwise the unique third ordinary color.                 *)
(*************************************************************************)
O3(c1, c2) == IF c1 = c2
                THEN c1
                ELSE CHOOSE c \in O2 : (c # c1) /\ (c # c2)

(*************************************************************************)
(* The sum of the finite function f over the finite set S.               *)
(*************************************************************************)
RECURSIVE O7(_, _)
O7(f, S) == IF S = {}
              THEN 0
              ELSE LET x == CHOOSE y \in S : TRUE
                   IN  f[x] + O7(f, S \ {x})

(*************************************************************************)
(* Type correctness of the creature records and of the meeting place.    *)
(*************************************************************************)
O9 == /\ V1 \in [O1 -> [color : O2 \cup {O4}, meetings : 0..N]]
      /\ V2 \in O1 \cup {O6}

(*************************************************************************)
(* Initially every creature has an arbitrary ordinary color and has met  *)
(* nobody, the meeting place is empty and no meeting has completed.      *)
(*************************************************************************)
Init == /\ V1 \in [O1 -> [color : O2, meetings : {0}]]
        /\ V2 = O6
        /\ V3 = 0

(*************************************************************************)
(* Creature cid goes to the meeting place.                               *)
(*                                                                       *)
(*   - while fewer than N meetings have completed, an empty meeting      *)
(*     place makes it wait there;                                        *)
(*   - a meeting place occupied by another creature makes both of them   *)
(*     take the complement of their colors, count the meeting and leave  *)
(*     the place empty;                                                  *)
(*   - once N meetings have completed, it fades, keeping its count.      *)
(*************************************************************************)
O5(cid) ==
  \/ /\ V3 < N
     /\ V2 = O6
     /\ V2' = cid
     /\ UNCHANGED <<V1, V3>>
  \/ /\ V2 # O6
     /\ V2 # cid
     /\ LET other == V2
            new   == O3(V1[cid].color, V1[other].color)
        IN  V1' = [V1 EXCEPT
                     ![cid]   = [color |-> new, meetings |-> @.meetings + 1],
                     ![other] = [color |-> new, meetings |-> @.meetings + 1]]
     /\ V2' = O6
     /\ V3' = V3 + 1
  \/ /\ V3 >= N
     /\ V2 = O6
     /\ V1' = [V1 EXCEPT ![cid].color = O4]
     /\ UNCHANGED <<V2, V3>>

Next == \E cid \in O1 : /\ V1[cid].color # O4
                        /\ O5(cid)

Spec == Init /\ [][Next]_<<V1, V2, V3>>

(*************************************************************************)
(* Once the N meetings have completed, the personal meeting counts add   *)
(* up to exactly twice N.                                                *)
(*************************************************************************)
O8 == (V3 = N) => O7([cid \in O1 |-> V1[cid].meetings], O1) = 2 * N

=========================================================================
