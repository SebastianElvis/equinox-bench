------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

VARIABLES V1, V2, V3, V4, V5

\* O1 is the set of process identities.
O1 == 1..N

\* O13 is the complete state tuple.
O13 == <<V1, V2, V3, V4, V5>>

\* O3 gives the parameter limits and the process partition.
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

Init ==
    /\ N \in Nat
    /\ T \in Nat
    /\ F \in Nat
    /\ N > 3 * T
    /\ T >= F
    /\ V2 \in SUBSET O1
    /\ Cardinality(V2) = F
    /\ V1 = O1 \ V2
    /\ V3 \in [O1 -> {"NoInitial", "Received"}]
    /\ V4 = [self \in O1 |-> {}]
    /\ V5 = {}

\* O6 is the restricted initialization with no initial value.
O6 ==
    /\ Init
    /\ V3 = [self \in O1 |-> "NoInitial"]

\* The next four operators are state predicates for the properties.
O4 == \A self \in V1 : V3[self] = "Received"

O5 == \A self \in V1 : V3[self] = "Accepted"

O7 == \E self \in V1 : V3[self] = "Accepted"

O8 == \A self \in V1 : V3[self] # "Accepted"

\* O10 and O11 are the echo and accept threshold tests.
O10(self) == Cardinality(V4'[self]) >= N - 2 * T

O11(self) == Cardinality(V4'[self]) >= N - T

\* O17 sends an echo after receipt of the initial value.
O17(self) ==
    /\ V3[self] = "Received"
    /\ V3' = [V3 EXCEPT ![self] = "Echoed"]
    /\ V5' = V5 \cup {self}

\* O18 sends an echo after receipt of the relay threshold.
O18(self) ==
    /\ V3[self] \in {"NoInitial", "Received"}
    /\ O10(self)
    /\ ~O11(self)
    /\ V3' = [V3 EXCEPT ![self] = "Echoed"]
    /\ V5' = V5 \cup {self}

\* O19 sends an echo and accepts after receipt of the accept threshold.
O19(self) ==
    /\ V3[self] \in {"NoInitial", "Received"}
    /\ O11(self)
    /\ V3' = [V3 EXCEPT ![self] = "Accepted"]
    /\ V5' = V5 \cup {self}

\* O20 accepts after this process has sent an echo.
O20(self) ==
    /\ V3[self] = "Echoed"
    /\ O11(self)
    /\ V3' = [V3 EXCEPT ![self] = "Accepted"]
    /\ V5' = V5

\* LocalReaction selects exactly one local reaction.
LocalReaction(self) ==
    \/ O17(self)
    \/ O18(self)
    \/ O19(self)
    \/ O20(self)

\* O9 is the receive fragment.
\* When includeByz is false, the step receives no new faulty echo.
O9(self, includeByz) ==
    /\ includeByz \in BOOLEAN
    /\ \E correctEchoes \in SUBSET V5 :
       \E faultyEchoes \in
          SUBSET (IF includeByz THEN V2 ELSE {}) :
           V4' = [V4 EXCEPT
                    ![self] = @ \cup correctEchoes \cup faultyEchoes]

ProcessStep(self, includeByz) ==
    /\ self \in V1
    /\ UNCHANGED <<V1, V2>>
    /\ O9(self, includeByz)
    /\ LocalReaction(self)

\* A1 is the complete ordinary step for one correct process.
A1(self) == ProcessStep(self, TRUE)

Next ==
    \/ \E self \in V1 : A1(self)
    \/ UNCHANGED O13

Spec ==
    /\ Init
    /\ [][Next]_O13
    /\ WF_O13(\E self \in V1 : ProcessStep(self, FALSE))

\* O2 is correctness. O12 is relay.
O2 == O4 ~> O5

O12 == O7 ~> O5

\* O16 is the no-broadcast behavior. It has no fairness condition.
O16 == O6 /\ [][Next]_O13

\* O15 is unforgeability. Check it with O16 as the behavior.
O15 == []O8

\* O14 gives all state domains.
O14 ==
    /\ V1 \in SUBSET O1
    /\ V2 \in SUBSET O1
    /\ V3 \in [O1 ->
                  {"NoInitial", "Received", "Echoed", "Accepted"}]
    /\ V4 \in [O1 -> SUBSET O1]
    /\ V5 \in SUBSET V1

=============================================================================
