----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, M, Faded, MeetingPlaceEmpty

VARIABLES V1, V2, V3

\* V1 maps a creature to its color and its completed meeting count.
\* V2 is the creature at the meeting place, or the empty value.
\* V3 is the number of completed meetings.

O1 == 1..M

O2 == {"blue", "red", "yellow"}

O4 == Faded

O6 == <<V1, V2, V3>>

O3(c1, c2) ==
    IF c1 = c2
    THEN c1
    ELSE CHOOSE c \in O2 : c # c1 /\ c # c2

RECURSIVE O7(_, _)
O7(f, S) ==
    IF S = {}
    THEN 0
    ELSE LET x == CHOOSE y \in S : TRUE
         IN f[x] + O7(f, S \ {x})

O9 ==
    /\ V1 \in [O1 -> [color : O2 \cup {O4}, count : 0..N]]
    /\ V2 \in O1 \cup {MeetingPlaceEmpty}
    /\ V3 \in 0..N

Init ==
    /\ N \in Nat \ {0}
    /\ M \in Nat \ {0}
    /\ O4 \notin O2
    /\ V1 \in [O1 -> [color : O2, count : {0}]]
    /\ V2 = MeetingPlaceEmpty
    /\ V3 = 0

O5(cid) ==
    /\ cid \in O1
    /\ V1[cid].color # O4
    /\ ( \/ /\ V3 < N
            /\ V2 = MeetingPlaceEmpty
            /\ V2' = cid
            /\ UNCHANGED <<V1, V3>>

       \/ \E waiter \in (O1 \ {cid}) :
            /\ V3 < N
            /\ V2 = waiter
            /\ V1' =
                 [V1 EXCEPT
                    ![cid].color = O3(V1[cid].color, V1[waiter].color),
                    ![cid].count = V1[cid].count + 1,
                    ![waiter].color = O3(V1[cid].color, V1[waiter].color),
                    ![waiter].count = V1[waiter].count + 1]
            /\ V2' = MeetingPlaceEmpty
            /\ V3' = V3 + 1

       \/ /\ V3 = N
            /\ V2 = MeetingPlaceEmpty
            /\ V1' = [V1 EXCEPT ![cid].color = O4]
            /\ UNCHANGED <<V2, V3>> )

Next == \E cid \in O1 : O5(cid)

Spec == Init /\ [][Next]_O6

O8 ==
    V3 = N =>
        O7([cid \in O1 |-> V1[cid].count], O1) = 2 * N

=============================================================================
