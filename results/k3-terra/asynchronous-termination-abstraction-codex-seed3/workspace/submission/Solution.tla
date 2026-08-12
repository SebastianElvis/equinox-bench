---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets

CONSTANT N

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

O4 == 1..N

O11 == N \in Nat

O10 == IsFiniteSet(O4)

O12 ==
  /\ \A i \in O4 : V1[i] = FALSE
  /\ \A i \in O4 : V2[i] = 0

Init ==
  /\ O11
  /\ V1 \in [O4 -> BOOLEAN]
  /\ V2 = [i \in O4 |-> 0]
  /\ V3 \in BOOLEAN
  /\ V3 => O12

A4(i) ==
  /\ i \in O4
  /\ V1[i]
  /\ V1' = [V1 EXCEPT ![i] = FALSE]
  /\ UNCHANGED V2
  /\ V3' \in (IF O12' THEN {V3, TRUE} ELSE {V3})

A3(i, j) ==
  /\ i \in O4
  /\ j \in O4
  /\ V1[i]
  /\ V2' = [V2 EXCEPT ![j] = @ + 1]
  /\ UNCHANGED <<V1, V3>>

A2(i) ==
  /\ i \in O4
  /\ V2[i] > 0
  /\ V1' = [V1 EXCEPT ![i] = TRUE]
  /\ V2' = [V2 EXCEPT ![i] = @ - 1]
  /\ UNCHANGED V3

A1 ==
  /\ O12
  /\ ~V3
  /\ V3' = TRUE
  /\ UNCHANGED <<V1, V2>>

Next ==
  \/ \E i \in O4 : A4(i)
  \/ \E i \in O4 : \E j \in O4 : A3(i, j)
  \/ \E i \in O4 : A2(i)
  \/ A1

O3 == Next \/ UNCHANGED vars

Spec == Init /\ [] [Next]_vars /\ WF_vars(A1)

O2 ==
  /\ V1 \in [O4 -> BOOLEAN]
  /\ V2 \in [O4 -> Nat]
  /\ V3 \in BOOLEAN

O5 == V3 => O12

O1 == O2 /\ O5

O8 == []O5

O6 ==
  (O12 /\ O3) =>
    /\ O12'
    /\ UNCHANGED <<V1, V2>>

TupleState(s) ==
  /\ s \in [1..3 -> [O4 -> BOOLEAN] \cup [O4 -> Nat] \cup BOOLEAN]
  /\ s[1] \in [O4 -> BOOLEAN]
  /\ s[2] \in [O4 -> Nat]
  /\ s[3] \in BOOLEAN

TerminatedState(s) ==
  IF TupleState(s)
  THEN
    /\ \A i \in O4 : s[1][i] = FALSE
    /\ \A i \in O4 : s[2][i] = 0
  ELSE FALSE

O7(hist) ==
  \A k \in DOMAIN hist \cap Nat :
    \A l \in DOMAIN hist \cap Nat :
      k <= l /\ TerminatedState(hist[k]) => TerminatedState(hist[l])

O9 == O12 ~> V3

TLCBound == V2 \in [O4 -> 0..N]

=============================================================================
