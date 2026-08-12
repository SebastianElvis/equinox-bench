---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

NoInitial == "no-initial"
HasInitial == "has-initial"
Echoed == "echoed"
Accepted == "accepted"

LocalStates == {NoInitial, HasInitial, Echoed, Accepted}

O1 == 1..N

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

O3 ==
  /\ N \in Nat
  /\ T \in Nat
  /\ F \in Nat
  /\ N > 3 * T
  /\ T >= F
  /\ V1 \subseteq O1
  /\ V2 \subseteq O1
  /\ V1 \cap V2 = {}
  /\ V1 \cup V2 = O1
  /\ Cardinality(V2) = F

O14 ==
  /\ O3
  /\ V3 \in [O1 -> LocalStates]
  /\ V4 \in [O1 -> SUBSET O1]
  /\ V5 \subseteq V1
  /\ \A self \in O1 : V4[self] \subseteq V5 \cup V2
  /\ V5 = {self \in V1 : V3[self] \in {Echoed, Accepted}}

Init ==
  /\ \E faulty \in SUBSET O1 :
       /\ Cardinality(faulty) = F
       /\ V2 = faulty
       /\ V1 = O1 \ faulty
  /\ V3 \in [O1 -> {NoInitial, HasInitial}]
  /\ V4 = [self \in O1 |-> {}]
  /\ V5 = {}

O4 == \A self \in V1 : V3[self] = HasInitial

O5 == \A self \in V1 : V3[self] = NoInitial

O6 ==
  /\ Init
  /\ \A self \in O1 : V3[self] = NoInitial

O7 == \E self \in V1 : V3[self] = Accepted

O8 == \A self \in V1 : V3[self] = Accepted

DeliverySet(includeByz) ==
  V5 \cup (IF includeByz THEN V2 ELSE {})

ReceiveUpdate(self, receivedAfter) ==
  /\ V4' = [V4 EXCEPT ![self] = receivedAfter]
  /\ UNCHANGED <<V1, V2>>

InitialEcho(self) ==
  /\ V3[self] = HasInitial
  /\ V3' = [V3 EXCEPT ![self] = Echoed]
  /\ V5' = V5 \cup {self}

ThresholdEcho(self, receivedAfter) ==
  /\ V3[self] = NoInitial
  /\ Cardinality(receivedAfter) >= N - 2 * T
  /\ Cardinality(receivedAfter) < N - T
  /\ V3' = [V3 EXCEPT ![self] = Echoed]
  /\ V5' = V5 \cup {self}

DirectAccept(self, receivedAfter) ==
  /\ V3[self] = NoInitial
  /\ Cardinality(receivedAfter) >= N - T
  /\ V3' = [V3 EXCEPT ![self] = Accepted]
  /\ V5' = V5 \cup {self}

EchoAccept(self, receivedAfter) ==
  /\ V3[self] = Echoed
  /\ Cardinality(receivedAfter) >= N - T
  /\ V3' = [V3 EXCEPT ![self] = Accepted]
  /\ UNCHANGED V5

InitialEchoStep(self, includeByz) ==
  /\ self \in V1
  /\ \E added \in SUBSET DeliverySet(includeByz) :
       /\ ReceiveUpdate(self, V4[self] \cup added)
       /\ InitialEcho(self)

ThresholdEchoStep(self, includeByz) ==
  /\ self \in V1
  /\ \E added \in SUBSET DeliverySet(includeByz) :
       /\ ReceiveUpdate(self, V4[self] \cup added)
       /\ ThresholdEcho(self, V4[self] \cup added)

DirectAcceptStep(self, includeByz) ==
  /\ self \in V1
  /\ \E added \in SUBSET DeliverySet(includeByz) :
       /\ ReceiveUpdate(self, V4[self] \cup added)
       /\ DirectAccept(self, V4[self] \cup added)

EchoAcceptStep(self, includeByz) ==
  /\ self \in V1
  /\ \E added \in SUBSET DeliverySet(includeByz) :
       /\ ReceiveUpdate(self, V4[self] \cup added)
       /\ EchoAccept(self, V4[self] \cup added)

O9(self, includeByz) ==
  \/ InitialEchoStep(self, includeByz)
  \/ ThresholdEchoStep(self, includeByz)
  \/ DirectAcceptStep(self, includeByz)
  \/ EchoAcceptStep(self, includeByz)

O10(self) == InitialEchoStep(self, TRUE)

O11(self) == ThresholdEchoStep(self, TRUE)

O17(self) == DirectAcceptStep(self, TRUE)

O18(self) == EchoAcceptStep(self, TRUE)

O19(self) == O10(self) \/ O11(self)

O20(self) == O17(self) \/ O18(self)

A1(self) == O9(self, TRUE)

Next ==
  \/ \E self \in V1 : A1(self)
  \/ UNCHANGED vars

O13 == O6 /\ [][Next]_vars

Spec ==
  /\ Init
  /\ [][Next]_vars
  /\ WF_vars(\E self \in V1 : O9(self, FALSE))

O2 == O4

O12 == (Init /\ O2) => <>O8

O16 == O7 ~> O8

O15 == O13 => [](\A self \in V1 : V3[self] # Accepted)

=================================================
