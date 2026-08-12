---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

VARIABLES V1, V2, V3, V4, V5

Vars == <<V1, V2, V3, V4, V5>>

Processes == 1..N

NoInitial == "NoInitial"
InitialReceived == "InitialReceived"
Echoed == "Echoed"
Accepted == "Accepted"

LocalStates == {NoInitial, InitialReceived, Echoed, Accepted}

O1 == Processes
O4 == LocalStates
O5 == Vars

O3 ==
    /\ N \in Nat
    /\ T \in Nat
    /\ F \in Nat
    /\ N > 3 * T
    /\ T >= F
    /\ F >= 0
    /\ V1 \subseteq Processes
    /\ V2 \subseteq Processes
    /\ V1 \cap V2 = {}
    /\ V1 \cup V2 = Processes
    /\ Cardinality(V1) = N - F
    /\ Cardinality(V2) = F

O14 ==
    /\ V1 \subseteq Processes
    /\ V2 \subseteq Processes
    /\ V3 \in [Processes -> LocalStates]
    /\ V4 \in [Processes -> SUBSET Processes]
    /\ V5 \subseteq V1
    /\ \A self \in Processes : V4[self] \subseteq V5 \cup V2

Init ==
    /\ V2 \in {faulty \in SUBSET Processes : Cardinality(faulty) = F}
    /\ V1 = Processes \ V2
    /\ V3 \in [Processes -> {NoInitial, InitialReceived}]
    /\ V4 = [self \in Processes |-> {}]
    /\ V5 = {}
    /\ O3

O6 ==
    /\ Init
    /\ V3 = [self \in Processes |-> NoInitial]

O7 == \A self \in V1 : V3[self] = InitialReceived

O8 == \A self \in V1 : V3[self] = Accepted

O15 == \A self \in V1 : V3[self] # Accepted

ReceiveUpdate(self, includeByz) ==
    /\ self \in V1
    /\ includeByz \in BOOLEAN
    /\ \E newMessages \in SUBSET
          (V5 \cup (IF includeByz THEN V2 ELSE {})) :
          V4' = [V4 EXCEPT ![self] = @ \cup newMessages]

O9(self, includeByz) ==
    /\ ReceiveUpdate(self, includeByz)
    /\ UNCHANGED <<V1, V2, V3, V5>>

O10(self) ==
    /\ self \in V1
    /\ V3[self] = InitialReceived
    /\ V3' = [V3 EXCEPT ![self] = Echoed]
    /\ V5' = V5 \cup {self}

O11(self) ==
    /\ self \in V1
    /\ V3[self] \in {NoInitial, InitialReceived}
    /\ Cardinality(V4'[self]) >= N - 2 * T
    /\ Cardinality(V4'[self]) < N - T
    /\ V3' = [V3 EXCEPT ![self] = Echoed]
    /\ V5' = V5 \cup {self}

O17(self) ==
    /\ self \in V1
    /\ V3[self] \in {NoInitial, InitialReceived}
    /\ Cardinality(V4'[self]) >= N - T
    /\ V3' = [V3 EXCEPT ![self] = Accepted]
    /\ V5' = V5 \cup {self}

O18(self) ==
    /\ self \in V1
    /\ V3[self] = Echoed
    /\ Cardinality(V4'[self]) >= N - T
    /\ V3' = [V3 EXCEPT ![self] = Accepted]
    /\ V5' = V5

Step(self, includeByz) ==
    /\ self \in V1
    /\ ReceiveUpdate(self, includeByz)
    /\ \/ O10(self)
       \/ O11(self)
       \/ O17(self)
       \/ O18(self)
    /\ UNCHANGED <<V1, V2>>

O19(self) == Step(self, FALSE)

O20(self) == Step(self, TRUE)

A1(self) == O20(self)

Next ==
    \/ \E self \in V1 : A1(self)
    \/ UNCHANGED Vars

FairStep == \E self \in V1 : O19(self)

Spec ==
    /\ Init
    /\ [][Next]_Vars
    /\ WF_Vars(FairStep)

O13 ==
    /\ O6
    /\ [][Next]_Vars

O2 == O7 => <>O8

O12 == (\E self \in V1 : V3[self] = Accepted) ~> O8

O16 == O6 => []O15

=================================================
