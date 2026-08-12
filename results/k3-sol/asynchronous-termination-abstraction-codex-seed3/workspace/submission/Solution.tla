------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences

CONSTANT N

VARIABLES V1, V2, V3

O4 == 1..N

O12 == <<V1, V2, V3>>

O11 ==
    /\ \A i \in O4 : ~V1[i]
    /\ \A i \in O4 : V2[i] = 0

Init ==
    /\ V1 \in [O4 -> BOOLEAN]
    /\ V2 = [i \in O4 |-> 0]
    /\ V3 \in BOOLEAN
    /\ V3 => O11

A4(i) ==
    /\ i \in O4
    /\ V1[i]
    /\ V1' = [V1 EXCEPT ![i] = FALSE]
    /\ UNCHANGED V2
    /\ V3' \in {V3, O11'}

A3(i, j) ==
    /\ i \in O4
    /\ j \in O4
    /\ V1[i]
    /\ UNCHANGED V1
    /\ V2' = [V2 EXCEPT ![j] = @ + 1]
    /\ UNCHANGED V3

A2(i) ==
    /\ i \in O4
    /\ V2[i] > 0
    /\ V1' = [V1 EXCEPT ![i] = TRUE]
    /\ V2' = [V2 EXCEPT ![i] = @ - 1]
    /\ UNCHANGED V3

A1 ==
    /\ O11
    /\ ~V3
    /\ V3' = TRUE
    /\ UNCHANGED <<V1, V2>>

Next ==
    \/ A1
    \/ \E i \in O4 : A2(i)
    \/ \E i \in O4 : \E j \in O4 : A3(i, j)
    \/ \E i \in O4 : A4(i)

O3 == Next \/ UNCHANGED O12

Spec ==
    /\ Init
    /\ [][Next]_O12
    /\ WF_O12(A1)

O10 == \A i \in O4 : V2[i] <= N

O1 ==
    /\ V1 \in [O4 -> BOOLEAN]
    /\ V2 \in [O4 -> Nat]
    /\ V3 \in BOOLEAN
    /\ V3 => O11

O8 == [] (V3 => O11)

O5 == O11 ~> V3

O2 == <>O11 => <>V3

O6 == (O11 /\ O3) => O11'

O7(hist) ==
    IF hist \in Seq(BOOLEAN)
    THEN
        \A k \in 1..Len(hist) :
            hist[k] => \A m \in k..Len(hist) : hist[m]
    ELSE
        LET SnapshotTerminated(snapshot) ==
                /\ \A i \in O4 : ~snapshot[1][i]
                /\ \A i \in O4 : snapshot[2][i] = 0
        IN
            \A k \in 1..Len(hist) :
                SnapshotTerminated(hist[k]) =>
                    \A m \in k..Len(hist) :
                        SnapshotTerminated(hist[m])

O9 == [] (O11 => []O11)

=============================================================================
