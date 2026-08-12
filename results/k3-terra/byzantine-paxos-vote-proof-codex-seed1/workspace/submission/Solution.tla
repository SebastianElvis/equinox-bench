---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets

CONSTANTS Value, Acceptor, Quorum, Ballot

VARIABLES V2, V1

vars == <<V2, V1>>

O14(a, b, v) == <<b, v>> \in V2[a]

O4(a, b) == \A v \in Value : ~O14(a, b, v)

O3(a, b) ==
  /\ V1[a] > b
  /\ O4(a, b)

O2(b, v) ==
  /\ b \in Ballot
  /\ v \in Value
  /\ \E q \in Quorum : \A a \in q : O14(a, b, v)

O5(v) == \E b \in Ballot : O2(b, v)

O1 ==
  /\ \A q \in Quorum : q \subseteq Acceptor
  /\ \A q1 \in Quorum : \A q2 \in Quorum : q1 \cap q2 # {}

O7(b, v) ==
  /\ b \in Ballot
  /\ v \in Value
  /\ \E q \in Quorum :
       \A a \in q :
         \A earlier \in Ballot :
           earlier < b => (O14(a, earlier, v) \/ O3(a, earlier))

O8 ==
  /\ V2 \in [Acceptor -> SUBSET (Ballot \X Value)]
  /\ V1 \in [Acceptor -> ({-1} \cup Ballot)]

O9 ==
  /\ Ballot \subseteq Nat
  /\ \A q \in Quorum : Cardinality(q) >= 2

O10 ==
  \A a \in Acceptor :
    \A b \in Ballot :
      \A v1 \in Value :
        \A v2 \in Value :
          O14(a, b, v1) /\ O14(a, b, v2) => v1 = v2

O11 ==
  \A a \in Acceptor :
    \A b \in Ballot :
      \A v \in Value : O14(a, b, v) => O7(b, v)

O12 ==
  \A a1 \in Acceptor :
    \A a2 \in Acceptor :
      \A b \in Ballot :
        \A v1 \in Value :
          \A v2 \in Value :
            O14(a1, b, v1) /\ O14(a2, b, v2) => v1 = v2

O13 ==
  \A a \in Acceptor :
    \A b \in Ballot : V1[a] < b => O4(a, b)

O15 ==
  \A v1 \in Value :
    \A v2 \in Value : O5(v1) /\ O5(v2) => v1 = v2

A1(self, b) ==
  /\ self \in Acceptor
  /\ b \in Ballot
  /\ b > V1[self]
  /\ V1' = [V1 EXCEPT ![self] = b]
  /\ UNCHANGED V2

A4(self, b, v) ==
  /\ self \in Acceptor
  /\ b \in Ballot
  /\ v \in Value
  /\ b >= V1[self]
  /\ O4(self, b)
  /\ \A other \in (Acceptor \ {self}) :
       \A otherValue \in Value :
         O14(other, b, otherValue) => otherValue = v
  /\ O7(b, v)
  /\ V2' = [V2 EXCEPT ![self] = @ \cup {<<b, v>>}]
  /\ V1' = [V1 EXCEPT ![self] = b]

A2(self, b) == \E v \in Value : A4(self, b, v)

A5(self) ==
  /\ self \in Acceptor
  /\ \E b \in Ballot : A1(self, b) \/ A2(self, b)

A3 == \E self \in Acceptor : A5(self)

Init ==
  /\ V2 = [a \in Acceptor |-> {}]
  /\ V1 = [a \in Acceptor |-> -1]

Next == A3

Spec == Init /\ [][Next]_vars

O6 == Spec => []O15

=============================================================================
