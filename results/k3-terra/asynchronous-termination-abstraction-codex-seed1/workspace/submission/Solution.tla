---------------- MODULE Solution ----------------
EXTENDS Naturals, Sequences

CONSTANT N

ASSUME N \in Nat

Nodes == 1..N

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

O4 ==
  \A i \in Nodes :
    /\ V1[i] = FALSE
    /\ V2[i] = 0

O12 ==
  /\ V1 \in [Nodes -> BOOLEAN]
  /\ V2 \in [Nodes -> Nat]
  /\ V3 \in BOOLEAN

Init ==
  /\ V1 \in [Nodes -> BOOLEAN]
  /\ V2 = [i \in Nodes |-> 0]
  /\ V3 \in BOOLEAN
  /\ V3 => O4

A4(i) ==
  /\ i \in Nodes
  /\ V1[i]
  /\ V1' = [V1 EXCEPT ![i] = FALSE]
  /\ V2' = V2
  /\ V3' \in {V3, V3 \/ O4'}

A3(i, j) ==
  /\ i \in Nodes
  /\ j \in Nodes
  /\ V1[i]
  /\ V1' = V1
  /\ V2' = [V2 EXCEPT ![j] = @ + 1]
  /\ V3' = V3

A2(i) ==
  /\ i \in Nodes
  /\ V2[i] > 0
  /\ V1' = [V1 EXCEPT ![i] = TRUE]
  /\ V2' = [V2 EXCEPT ![i] = @ - 1]
  /\ V3' = V3

A1 ==
  /\ O4
  /\ ~V3
  /\ V3' = TRUE
  /\ UNCHANGED <<V1, V2>>

Next ==
  \/ \E i \in Nodes : A4(i)
  \/ \E i \in Nodes : \E j \in Nodes : A3(i, j)
  \/ \E i \in Nodes : A2(i)
  \/ A1

O3 == Next \/ UNCHANGED vars

Spec == Init /\ []O3 /\ WF_vars(A1)

O1 == V3 => O4

O2 == Init => O1

O5 == O1 /\ O3 => O1'

O6 == O4 /\ Next => UNCHANGED <<V1, V2>>

TerminatedState(s) ==
  \A i \in Nodes :
    /\ s[1][i] = FALSE
    /\ s[2][i] = 0

WorkPart(s) == <<s[1], s[2]>>

O7(hist) ==
  \A k \in DOMAIN hist :
    TerminatedState(hist[k]) =>
      \A m \in DOMAIN hist :
        k < m => WorkPart(hist[m]) = WorkPart(hist[k])

O8 == []O1

O9 == O4 ~> V3

O10 == V2 \in [Nodes -> 0..N]

O11 == (O4 /\ ~V3) => ENABLED A1

=================================================
