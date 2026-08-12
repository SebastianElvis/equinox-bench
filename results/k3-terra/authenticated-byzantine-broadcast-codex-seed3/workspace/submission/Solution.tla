------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

VARIABLES V1, V2, V3, V4, V5

vars == <<V1, V2, V3, V4, V5>>

\* V1 is the set of correct processes.
\* V2 is the set of faulty processes.
\* V3 stores each local protocol state.
\* V4 stores the authenticated echoes received by each process.
\* V5 stores the echoes sent by correct processes.

Proc == 1..N

LocalStates == {"NoInitial", "Initial", "Echoed", "Accepted"}

O1 == Proc

\* O2 is true when every correct process has the initial value.
O2 == \A self \in V1 : V3[self] = "Initial"

O3 ==
    /\ N \in Nat
    /\ T \in Nat
    /\ F \in Nat
    /\ N > 3 * T
    /\ T >= F
    /\ V1 \subseteq Proc
    /\ V2 \subseteq Proc
    /\ V1 \cap V2 = {}
    /\ V1 \cup V2 = Proc
    /\ Cardinality(V2) = F

O4 == {self \in V1 : V3[self] = "Initial"}

O5 == {self \in V1 : V3[self] = "Accepted"}

\* This initialization does not give any process the initial value.
O6 ==
    /\ N \in Nat
    /\ T \in Nat
    /\ F \in Nat
    /\ N > 3 * T
    /\ T >= F
    /\ \E faulty \in SUBSET Proc:
          /\ Cardinality(faulty) = F
          /\ V2 = faulty
          /\ V1 = Proc \ faulty
    /\ V3 = [self \in Proc |-> "NoInitial"]
    /\ V4 = [self \in Proc |-> {}]
    /\ V5 = {}

O7 == O2

O8 == \A self \in V1 : V3[self] = "Accepted"

\* O9 gives every received-echo set that this process can have after a receive.
\* A faulty identity is available only when includeByz is TRUE.
O9(self, includeByz) ==
    { echoes \in SUBSET (V5 \cup (IF includeByz THEN V2 ELSE {})) :
        V4[self] \subseteq echoes }

O10(self) == Cardinality(V4[self]) >= N - 2 * T

O11(self) == Cardinality(V4[self]) >= N - T

\* Once one correct process accepts, every correct process accepts eventually.
O12 == (\E self \in V1 : V3[self] = "Accepted") ~> O8

\* This behavior starts from O6.  It has no fairness requirement.
O13 == O6 /\ [][Next]_vars

O14 ==
    /\ V3 \in [Proc -> LocalStates]
    /\ V4 \in [Proc -> SUBSET Proc]
    /\ V5 \subseteq V1
    /\ \A self \in V1 : V4[self] \subseteq V5 \cup V2
    /\ \A self \in V1 :
          (V3[self] \in {"Echoed", "Accepted"}) => self \in V5
    /\ \A self \in V1 :
          self \in V5 => V3[self] \in {"Echoed", "Accepted"}

\* Under the no-initial-value behavior, no correct process can accept.
O15 == O13 => [](\A self \in V1 : V3[self] # "Accepted")

\* Under the ordinary behavior, initial delivery to every correct process ends
\* with acceptance by every correct process.
O16 == O2 => <>O8

\* The four local reaction guards use a received set after the receive part.
CanEchoInitial(self, echoes) == V3[self] = "Initial"

CanEchoThreshold(self, echoes) ==
    /\ V3[self] = "NoInitial"
    /\ Cardinality(echoes) >= N - 2 * T
    /\ Cardinality(echoes) < N - T

CanAcceptDirect(self, echoes) ==
    /\ V3[self] = "NoInitial"
    /\ Cardinality(echoes) >= N - T

CanAcceptEchoed(self, echoes) ==
    /\ V3[self] = "Echoed"
    /\ Cardinality(echoes) >= N - T

\* O17 through O20 describe the four local reactions at the current state.
O17(self) == CanEchoInitial(self, V4[self])

O18(self) == CanEchoThreshold(self, V4[self])

O19(self) == CanAcceptDirect(self, V4[self])

O20(self) == CanAcceptEchoed(self, V4[self])

NoReaction(self, echoes) ==
    /\ V3[self] = "Accepted"
    \/ /\ V3[self] = "NoInitial"
       /\ Cardinality(echoes) < N - 2 * T
    \/ /\ V3[self] = "Echoed"
       /\ Cardinality(echoes) < N - T

Step(self, includeByz) ==
    /\ self \in V1
    /\ \E echoes \in O9(self, includeByz):
          /\ V1' = V1
          /\ V2' = V2
          /\ V4' = [V4 EXCEPT ![self] = echoes]
          /\ \/ /\ CanEchoInitial(self, echoes)
                /\ V3' = [V3 EXCEPT ![self] = "Echoed"]
                /\ V5' = V5 \cup {self}
             \/ /\ CanEchoThreshold(self, echoes)
                /\ V3' = [V3 EXCEPT ![self] = "Echoed"]
                /\ V5' = V5 \cup {self}
             \/ /\ CanAcceptDirect(self, echoes)
                /\ V3' = [V3 EXCEPT ![self] = "Accepted"]
                /\ V5' = V5 \cup {self}
             \/ /\ CanAcceptEchoed(self, echoes)
                /\ V3' = [V3 EXCEPT ![self] = "Accepted"]
                /\ V5' = V5
             \/ /\ NoReaction(self, echoes)
                /\ UNCHANGED <<V3, V5>>

\* A1 is one correct-process step.  It can include faulty echoes.
A1(self) == \E includeByz \in BOOLEAN : Step(self, includeByz)

CorrectOnlyStep(self) == Step(self, FALSE)

Init ==
    /\ N \in Nat
    /\ T \in Nat
    /\ F \in Nat
    /\ N > 3 * T
    /\ T >= F
    /\ \E faulty \in SUBSET Proc:
          /\ Cardinality(faulty) = F
          /\ V2 = faulty
          /\ V1 = Proc \ faulty
    /\ V3 \in [Proc -> {"NoInitial", "Initial"}]
    /\ V4 = [self \in Proc |-> {}]
    /\ V5 = {}

Next == (\E self \in V1 : A1(self)) \/ UNCHANGED vars

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ WF_vars(\E self \in V1 : CorrectOnlyStep(self))

\* This theorem is useful with the O13 behavior.
NoInitialUnforgeability ==
    O15

=============================================================================
