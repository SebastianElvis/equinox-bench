---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* The Chameneos concurrency game.  M creatures repeatedly enter a meeting  *)
(* place that holds at most one waiting creature.  When two distinct        *)
(* creatures meet, both take the complement of their two colors and both    *)
(* bump their personal meeting count.  After N pairwise meetings have been  *)
(* completed, a creature that reaches the empty meeting place fades.        *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS N, M

ASSUME /\ N \in Nat \ {0}
       /\ M \in Nat \ {0}

VARIABLES V1,     \* creature id -> [color |-> ..., meetings |-> ...]
          V2,     \* the waiting creature, or the empty marker
          V3      \* number of completed pairwise meetings

(***************************************************************************)
(* Sum of the finite function f over the finite set S.                     *)
(***************************************************************************)
RECURSIVE O7(_, _)
O7(f, S) == IF S = {}
              THEN 0
              ELSE LET x == CHOOSE y \in S : TRUE
                   IN  f[x] + O7(f, S \ {x})

(***************************************************************************)
(* The three ordinary colors, and a value that is not one of them.         *)
(***************************************************************************)
O2 == {"blue", "red", "yellow"}

Faded == "faded"
O4 == Faded

(***************************************************************************)
(* The complement of two colors: the common color when they agree, and     *)
(* otherwise the unique remaining ordinary color.                          *)
(***************************************************************************)
O3(c1, c2) == IF c1 = c2
                THEN c1
                ELSE CHOOSE c \in O2 : c # c1 /\ c # c2

(***************************************************************************)
(* The creature identifiers and the empty meeting place.                   *)
(***************************************************************************)
O1 == 1 .. M

MeetingPlaceEmpty == 0
O6 == MeetingPlaceEmpty

(***************************************************************************)
(* Type correctness of the creature records and of the meeting place.      *)
(***************************************************************************)
O9 == /\ V1 \in [O1 -> [color : O2 \cup {O4}, meetings : 0 .. N]]
      /\ V2 \in O1 \cup {O6}

Init == /\ V1 \in [O1 -> [color : O2, meetings : {0}]]
        /\ V2 = O6
        /\ V3 = 0

(***************************************************************************)
(* The step of creature cid.                                               *)
(*                                                                         *)
(*   - before N meetings, an empty meeting place is simply entered;        *)
(*   - a meeting place held by another creature yields a meeting;          *)
(*   - once N meetings are done, reaching the empty place makes the        *)
(*     creature fade, keeping its personal count.                          *)
(***************************************************************************)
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
                     ![cid]   = [color |-> new, meetings |-> V1[cid].meetings + 1],
                     ![other] = [color |-> new, meetings |-> V1[other].meetings + 1]]
     /\ V2' = O6
     /\ V3' = V3 + 1
  \/ /\ V3 = N
     /\ V2 = O6
     /\ V1' = [V1 EXCEPT ![cid] = [color |-> O4, meetings |-> V1[cid].meetings]]
     /\ UNCHANGED <<V2, V3>>

Next == \E cid \in O1 : /\ V1[cid].color # O4
                        /\ O5(cid)

Spec == Init /\ [][Next]_<<V1, V2, V3>>

(***************************************************************************)
(* Once the global count reaches N, the personal counts sum to 2*N.        *)
(***************************************************************************)
O8 == (V3 = N) => O7([c \in O1 |-> V1[c].meetings], O1) = 2 * N

=============================================================================
