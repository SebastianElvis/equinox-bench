------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

VARIABLES V1, V2, V3, V4, V5

NoInitialState == "no-initial"
InitialState   == "initial"
EchoedState    == "echoed"
AcceptedState  == "accepted"

\* The process set.
O1 == 1..N

\* The set of local states.
O4 == {NoInitialState, InitialState, EchoedState, AcceptedState}

\* The tuple of all variables.
O15 == <<V1, V2, V3, V4, V5>>

\* V1 is the correct set. V2 is the faulty set.
O3 ==
    /\ N \in Nat
    /\ T \in Nat
    /\ F \in Nat
    /\ N > 3 * T
    /\ F <= T
    /\ V1 \subseteq O1
    /\ V2 \subseteq O1
    /\ V1 \cup V2 = O1
    /\ V1 \cap V2 = {}
    /\ Cardinality(V2) = F
    /\ Cardinality(V1) = N - F

\* O14 gives the domain of each state variable.
O14 ==
    /\ V1 \in SUBSET O1
    /\ V2 \in SUBSET O1
    /\ V3 \in [O1 -> O4]
    /\ V4 \in [O1 -> SUBSET O1]
    /\ V5 \in SUBSET V1

Init ==
    /\ V2 \in SUBSET O1
    /\ Cardinality(V2) = F
    /\ V1 = O1 \ V2
    /\ V3 \in [O1 -> {NoInitialState, InitialState}]
    /\ V4 = [self \in O1 |-> {}]
    /\ V5 = {}
    /\ O3

\* O6 is the restricted initialization with no initial value.
O6 ==
    /\ Init
    /\ V3 = [self \in O1 |-> NoInitialState]

\* O9 contains all permitted receive results for one process.
O9(self, includeByz) ==
    {inbox \in SUBSET O1 :
        /\ V4[self] \subseteq inbox
        /\ inbox \subseteq
              (V4[self] \cup V5 \cup
                  (IF includeByz THEN V2 ELSE {}))}

\* These operators identify the four local reactions.
O10(self) == V3[self] = InitialState
O11(self) == V3[self] = NoInitialState
O17(self) == Cardinality(V4[self]) >= N - 2 * T
O18(self) == Cardinality(V4[self]) < N - T
O19(self) == Cardinality(V4[self]) >= N - T
O20(self) == V3[self] = EchoedState

ProcessStep(self, includeByz) ==
    /\ self \in V1
    /\ UNCHANGED <<V1, V2>>
    /\ \E inbox \in O9(self, includeByz) :
        /\ V4' = [V4 EXCEPT ![self] = inbox]
        /\ \/ /\ O10(self)
              /\ V3' = [V3 EXCEPT ![self] = EchoedState]
              /\ V5' = V5 \cup {self}
           \/ /\ O11(self)
              /\ (O17(self))'
              /\ (O18(self))'
              /\ V3' = [V3 EXCEPT ![self] = EchoedState]
              /\ V5' = V5 \cup {self}
           \/ /\ O11(self)
              /\ (O19(self))'
              /\ V3' = [V3 EXCEPT ![self] = AcceptedState]
              /\ V5' = V5 \cup {self}
           \/ /\ O20(self)
              /\ (O19(self))'
              /\ V3' = [V3 EXCEPT ![self] = AcceptedState]
              /\ V5' = V5

\* A1 permits correct echoes and arbitrary faulty echoes.
A1(self) == ProcessStep(self, TRUE)

\* O8 is the aggregate step that receives no new faulty echo.
O8 == \E self \in V1 : ProcessStep(self, FALSE)

Next ==
    \/ \E self \in V1 : A1(self)
    \/ UNCHANGED O15

Spec ==
    /\ Init
    /\ [][Next]_O15
    /\ WF_O15(O8)

\* O16 is the no-broadcast behavior. It does not add fairness.
O16 == O6 /\ [][Next]_O15

\* All correct processes received the initial value.
O5 == \A self \in V1 : V3[self] = InitialState

\* All correct processes accepted the value.
O7 == \A self \in V1 : V3[self] = AcceptedState

\* Correctness.
O13 == O5 => <>O7

\* Relay.
O2 == (\E self \in V1 : V3[self] = AcceptedState) ~> O7

\* Unforgeability.
O12 ==
    (\A self \in V1 : V3[self] = NoInitialState)
        => [](\A self \in V1 : V3[self] # AcceptedState)

=============================================================================
