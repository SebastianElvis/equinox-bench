----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

VARIABLES V1, V2, V3, V4, V5

\* V1 is the set of correct processes.
\* V2 is the set of faulty processes.
\* V3 gives the local state of each process.
\* V4 gives the set of echo senders that each process has received.
\* V5 is the set of correct processes that sent an echo.

O1 == 1..N

NotReceived == "notReceived"
Received == "received"
Echoed == "echoed"
Accepted == "accepted"

O4 == N - (2 * T)
O5 == N - T
O7 == {NotReceived, Received, Echoed, Accepted}
O8 == {NotReceived, Received}

O13 == <<V1, V2, V3, V4, V5>>

O14 ==
    /\ V1 \in SUBSET O1
    /\ V2 \in SUBSET O1
    /\ V3 \in [O1 -> O7]
    /\ V4 \in [O1 -> SUBSET O1]
    /\ V5 \in SUBSET V1

O3 ==
    /\ N \in Nat
    /\ T \in Nat
    /\ F \in Nat
    /\ N > 3 * T
    /\ T >= F
    /\ V1 \cup V2 = O1
    /\ V1 \cap V2 = {}
    /\ Cardinality(V2) = F

Init ==
    /\ V2 \in {faulty \in SUBSET O1 : Cardinality(faulty) = F}
    /\ V1 = O1 \ V2
    /\ O3
    /\ V3 \in [O1 -> O8]
    /\ V4 = [self \in O1 |-> {}]
    /\ V5 = {}

O6 ==
    /\ Init
    /\ V3 = [self \in O1 |-> NotReceived]

\* O9 gives all receive results for one atomic process step.
\* A false includeByz value permits only new correct echoes.
O9(self, includeByz) ==
    {receivedNext \in SUBSET O1 :
        /\ V4[self] \subseteq receivedNext
        /\ receivedNext \subseteq
              (V4[self] \cup V5 \cup
                  IF includeByz THEN V2 ELSE {})}

O10(self) == V3[self] = Received
O11(self) == V3[self] \in {NotReceived, Received}
O17(self) == Cardinality(V4[self]) >= O4
O18(self) == Cardinality(V4[self]) < O5
O19(self) == Cardinality(V4[self]) >= O5
O20(self) == V3[self] = Echoed

InitialEcho(self, receivedNext) ==
    /\ V3[self] = Received
    /\ V3' = [V3 EXCEPT ![self] = Echoed]
    /\ V5' = V5 \cup {self}

ThresholdEcho(self, receivedNext) ==
    /\ V3[self] \in {NotReceived, Received}
    /\ Cardinality(receivedNext) >= O4
    /\ Cardinality(receivedNext) < O5
    /\ V3' = [V3 EXCEPT ![self] = Echoed]
    /\ V5' = V5 \cup {self}

DirectAccept(self, receivedNext) ==
    /\ V3[self] \in {NotReceived, Received}
    /\ Cardinality(receivedNext) >= O5
    /\ V3' = [V3 EXCEPT ![self] = Accepted]
    /\ V5' = V5 \cup {self}

EchoedAccept(self, receivedNext) ==
    /\ V3[self] = Echoed
    /\ Cardinality(receivedNext) >= O5
    /\ V3' = [V3 EXCEPT ![self] = Accepted]
    /\ V5' = V5

ProcessStep(self, includeByz) ==
    \E receivedNext \in O9(self, includeByz) :
        /\ V4' = [V4 EXCEPT ![self] = receivedNext]
        /\ \/ InitialEcho(self, receivedNext)
           \/ ThresholdEcho(self, receivedNext)
           \/ DirectAccept(self, receivedNext)
           \/ EchoedAccept(self, receivedNext)
        /\ UNCHANGED <<V1, V2>>

A1(self) == ProcessStep(self, TRUE)

CorrectOnlyStep == \E self \in V1 : ProcessStep(self, FALSE)

Next ==
    \/ \E self \in V1 : A1(self)
    \/ UNCHANGED O13

Spec ==
    /\ Init
    /\ [][Next]_O13
    /\ WF_O13(CorrectOnlyStep)

AllCorrectReceived == \A self \in V1 : V3[self] = Received
AllCorrectAccepted == \A self \in V1 : V3[self] = Accepted
SomeCorrectAccepted == \E self \in V1 : V3[self] = Accepted
NoCorrectAccepted == \A self \in V1 : V3[self] # Accepted
NoCorrectReceived == \A self \in V1 : V3[self] = NotReceived

\* Correctness.
O2 == AllCorrectReceived ~> AllCorrectAccepted

\* Relay.
O12 == SomeCorrectAccepted ~> AllCorrectAccepted

\* This behavior starts without the broadcaster value and has no fairness.
O15 == O6 /\ [][Next]_O13

\* Unforgeability. Faulty local states do not affect this property.
O16 == NoCorrectReceived => []NoCorrectAccepted

=============================================================================
