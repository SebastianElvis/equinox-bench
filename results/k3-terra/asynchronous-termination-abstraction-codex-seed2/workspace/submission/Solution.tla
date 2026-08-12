------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANT N

VARIABLES V1, V2, V3

O11 == 1..N

O10 == IsFiniteSet(O11)

O12 == <<V1, V2, V3>>

Quiescent(activity, pending) ==
  \A i \in O11 :
    /\ activity[i] = FALSE
    /\ pending[i] = 0

O4 == Quiescent(V1, V2)

O2 == V3 => O4

O1 ==
  /\ V1 \in [O11 -> BOOLEAN]
  /\ V2 \in [O11 -> Nat]
  /\ V3 \in BOOLEAN
  /\ O2

Init ==
  /\ V1 \in [O11 -> BOOLEAN]
  /\ V2 = [i \in O11 |-> 0]
  /\ V3 \in BOOLEAN
  /\ O2

A4(i) ==
  /\ i \in O11
  /\ V1[i] = TRUE
  /\ V1' = [V1 EXCEPT ![i] = FALSE]
  /\ UNCHANGED V2
  /\ V3' \in {V3, V3 \/ Quiescent(V1', V2')}

A3(i, j) ==
  /\ i \in O11
  /\ j \in O11
  /\ V1[i] = TRUE
  /\ UNCHANGED V1
  /\ V2' = [V2 EXCEPT ![j] = @ + 1]
  /\ UNCHANGED V3

A2(i) ==
  /\ i \in O11
  /\ V2[i] > 0
  /\ V1' = [V1 EXCEPT ![i] = TRUE]
  /\ V2' = [V2 EXCEPT ![i] = @ - 1]
  /\ UNCHANGED V3

A1 ==
  /\ O4
  /\ V3 = FALSE
  /\ UNCHANGED <<V1, V2>>
  /\ V3' = TRUE

Next ==
  \/ A1
  \/ \E i \in O11 : A4(i)
  \/ \E i \in O11 : \E j \in O11 : A3(i, j)
  \/ \E i \in O11 : A2(i)

O3 == Next \/ UNCHANGED O12

O5 == O4 /\ V3 = FALSE => ENABLED A1

O6 == O4 => Quiescent(V1', V2')

HistoryQuiescent(state) == Quiescent(state[1], state[2])

O7(hist) ==
  \A i \in DOMAIN hist :
    \A j \in DOMAIN hist :
      i <= j /\ HistoryQuiescent(hist[i])
        => HistoryQuiescent(hist[j])

O8 == []O2

O9 == O4 ~> (V3 = TRUE)

Spec == Init /\ []O3 /\ WF_O12(A1)

=============================================================================
