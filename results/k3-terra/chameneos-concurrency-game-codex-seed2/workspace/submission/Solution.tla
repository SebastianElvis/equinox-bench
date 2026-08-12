---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, M, Faded, MeetingPlaceEmpty

VARIABLES V1, V2, V3

O1 == 1..M

O2 == {"blue", "red", "yellow"}

O3(c1, c2) ==
  IF c1 = c2
    THEN c1
    ELSE CHOOSE c \in O2 : c # c1 /\ c # c2

O4 == Faded

O6 == <<V1, V2, V3>>

RECURSIVE O7(_, _)
O7(f, S) ==
  IF S = {}
    THEN 0
    ELSE LET cid == CHOOSE x \in S : TRUE
         IN f[cid] + O7(f, S \ {cid})

Init ==
  /\ V1 \in [O1 -> [color : O2, meetings : {0}]]
  /\ V2 = MeetingPlaceEmpty
  /\ V3 = 0

O5(cid) ==
  /\ cid \in O1
  /\ V1[cid].color # O4
  /\ \/ /\ V3 < N
        /\ V2 = MeetingPlaceEmpty
        /\ V2' = cid
        /\ UNCHANGED <<V1, V3>>
     \/ /\ V3 < N
        /\ V2 \in O1 \ {cid}
        /\ V1[V2].color # O4
        /\ LET entrant == V1[cid]
               waiter == V1[V2]
               newColor == O3(entrant.color, waiter.color)
           IN /\ V1' =
                    [V1 EXCEPT
                      ![cid] = [color |-> newColor,
                                 meetings |-> entrant.meetings + 1],
                      ![V2] = [color |-> newColor,
                                meetings |-> waiter.meetings + 1]]
              /\ V2' = MeetingPlaceEmpty
              /\ V3' = V3 + 1
     \/ /\ V3 = N
        /\ V2 = MeetingPlaceEmpty
        /\ V1' =
             [V1 EXCEPT
               ![cid] = [color |-> O4,
                          meetings |-> V1[cid].meetings]]
        /\ UNCHANGED <<V2, V3>>

Next == \E cid \in O1 : O5(cid)

Spec == Init /\ [][Next]_O6

O8 ==
  V3 = N =>
    O7([cid \in O1 |-> V1[cid].meetings], O1) = 2 * N

O9 ==
  /\ V1 \in [O1 -> [color : O2 \cup {O4}, meetings : 0..N]]
  /\ V2 \in O1 \cup {MeetingPlaceEmpty}
  /\ V3 \in 0..N

=================================================
