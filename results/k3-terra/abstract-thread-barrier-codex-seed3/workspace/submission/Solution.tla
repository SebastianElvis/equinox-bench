---------------- MODULE Solution ----------------
EXTENDS Naturals

CONSTANT N

VARIABLE V1

Proc == 1..N
vars == <<V1>>

ASSUME N \in Nat \ {0}

Init ==
  V1 = [self \in Proc |-> "b0"]

A1(self) ==
  /\ self \in Proc
  /\ V1[self] = "b0"
  /\ V1' = [V1 EXCEPT ![self] = "b1"]

A2 ==
  /\ \A self \in Proc : V1[self] = "b1"
  /\ V1' = [self \in Proc |-> "b0"]

Next ==
  \/ \E self \in Proc : A1(self)
  \/ A2

Spec ==
  Init /\ [][Next]_vars

O1 ==
  \A self \in Proc :
    (V1[self] = "b1" /\ V1'[self] = "b0") =>
      \A other \in Proc : V1[other] = "b1"

O2 == []O1

O3 ==
  V1 \in [Proc -> {"b0", "b1"}]

=================================================
