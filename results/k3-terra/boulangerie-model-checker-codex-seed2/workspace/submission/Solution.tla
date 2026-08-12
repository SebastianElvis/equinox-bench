------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, MaxNat

VARIABLES V3, V1, V5, V7, V2, V4, V6

vars == <<V3, V1, V5, V7, V2, V4, V6>>

Procs == 1..N

ProcSet == SUBSET Procs

TicketValues == 0..MaxNat

PreviousValues == {0 - 1} \cup TicketValues

ControlStates ==
  {"ncs", "e1", "e2", "e3", "e3w", "e4", "w1", "w2", "cs", "exit", "exitw"}

NatOverride == TicketValues

Init ==
  /\ V3 = [self \in Procs |-> "ncs"]
  /\ V1 = [self \in Procs |-> FALSE]
  /\ V5 = [self \in Procs |-> 0]
  /\ V7 = [self \in Procs |-> self]
  /\ V2 = [self \in Procs |-> 0]
  /\ V4 = [self \in Procs |-> {}]
  /\ V6 = [self \in Procs |-> 0 - 1]

ncs(self) ==
  /\ V3[self] = "ncs"
  /\ V3' = [V3 EXCEPT ![self] = "e1"]
  /\ UNCHANGED <<V1, V5, V7, V2, V4, V6>>

e1(self) ==
  /\ V3[self] = "e1"
  /\ V3' = [V3 EXCEPT ![self] = "e2"]
  /\ V1' = [V1 EXCEPT ![self] = TRUE]
  /\ V2' = [V2 EXCEPT ![self] = 0]
  /\ V4' = [V4 EXCEPT ![self] = Procs]
  /\ UNCHANGED <<V5, V7, V6>>

e2(self) ==
  /\ V3[self] = "e2"
  /\ IF V4[self] = {}
     THEN /\ V3' = [V3 EXCEPT ![self] = "e3"]
          /\ UNCHANGED <<V1, V5, V7, V2, V4, V6>>
     ELSE \E peer \in V4[self]:
            /\ V2' =
                 [V2 EXCEPT ![self] =
                    IF V5[peer] > V2[self] THEN V5[peer] ELSE V2[self]]
            /\ V4' = [V4 EXCEPT ![self] = @ \ {peer}]
            /\ UNCHANGED <<V3, V1, V5, V7, V6>>

e3(self) ==
  \/ /\ V3[self] = "e3"
     /\ \E value \in TicketValues:
          /\ V3' = [V3 EXCEPT ![self] = "e3w"]
          /\ V5' = [V5 EXCEPT ![self] = value]
          /\ UNCHANGED <<V1, V7, V2, V4, V6>>
  \/ /\ V3[self] = "e3w"
     /\ V2[self] < MaxNat
     /\ V3' = [V3 EXCEPT ![self] = "e4"]
     /\ V5' = [V5 EXCEPT ![self] = V2[self] + 1]
     /\ UNCHANGED <<V1, V7, V2, V4, V6>>
  \/ /\ V3[self] = "e3w"
     /\ V2[self] = MaxNat
     /\ \E value \in TicketValues:
          /\ V5' = [V5 EXCEPT ![self] = value]
          /\ UNCHANGED <<V3, V1, V7, V2, V4, V6>>

e4(self) ==
  /\ V3[self] = "e4"
  /\ V3' = [V3 EXCEPT ![self] = "w1"]
  /\ V1' = [V1 EXCEPT ![self] = FALSE]
  /\ V4' =
       [V4 EXCEPT ![self] =
          IF V5[self] = 1
          THEN {peer \in Procs : peer < self}
          ELSE Procs \ {self}]
  /\ V2' = [V2 EXCEPT ![self] = 0]
  /\ V6' = [V6 EXCEPT ![self] = 0 - 1]
  /\ UNCHANGED <<V5, V7>>

w1(self) ==
  /\ V3[self] = "w1"
  /\ IF V4[self] = {}
     THEN /\ V3' = [V3 EXCEPT ![self] = "cs"]
          /\ V7' = [V7 EXCEPT ![self] = self]
          /\ V6' = [V6 EXCEPT ![self] = 0 - 1]
          /\ UNCHANGED <<V1, V5, V2, V4>>
     ELSE \E peer \in V4[self]:
            /\ V1[peer] = FALSE
            /\ V3' = [V3 EXCEPT ![self] = "w2"]
            /\ V7' = [V7 EXCEPT ![self] = peer]
            /\ V6' = [V6 EXCEPT ![self] = 0 - 1]
            /\ UNCHANGED <<V1, V5, V2, V4>>

Before(i, j) ==
  (V5[i] < V5[j]) \/ ((V5[i] = V5[j]) /\ (i < j))

w2(self) ==
  /\ V3[self] = "w2"
  /\ IF (V5[V7[self]] = 0)
        \/ Before(self, V7[self])
        \/ ((V6[self] # (0 - 1)) /\ (V6[self] # V5[V7[self]]))
     THEN /\ V3' = [V3 EXCEPT ![self] = "w1"]
          /\ V4' = [V4 EXCEPT ![self] = @ \ {V7[self]}]
          /\ V7' = [V7 EXCEPT ![self] = self]
          /\ V6' = [V6 EXCEPT ![self] = 0 - 1]
          /\ UNCHANGED <<V1, V5, V2>>
     ELSE /\ V6' = [V6 EXCEPT ![self] = V5[V7[self]]]
          /\ UNCHANGED <<V3, V1, V5, V7, V2, V4>>

cs(self) ==
  /\ V3[self] = "cs"
  /\ V3' = [V3 EXCEPT ![self] = "exit"]
  /\ V7' = [V7 EXCEPT ![self] = self]
  /\ V2' = [V2 EXCEPT ![self] = 0]
  /\ V4' = [V4 EXCEPT ![self] = {}]
  /\ V6' = [V6 EXCEPT ![self] = 0 - 1]
  /\ UNCHANGED <<V1, V5>>

exit(self) ==
  \/ /\ V3[self] = "exit"
     /\ \E value \in TicketValues:
          /\ V3' = [V3 EXCEPT ![self] = "exitw"]
          /\ V5' = [V5 EXCEPT ![self] = value]
          /\ UNCHANGED <<V1, V7, V2, V4, V6>>
  \/ /\ V3[self] = "exitw"
     /\ V3' = [V3 EXCEPT ![self] = "ncs"]
     /\ V5' = [V5 EXCEPT ![self] = 0]
     /\ V7' = [V7 EXCEPT ![self] = self]
     /\ V2' = [V2 EXCEPT ![self] = 0]
     /\ V4' = [V4 EXCEPT ![self] = {}]
     /\ V6' = [V6 EXCEPT ![self] = 0 - 1]
     /\ UNCHANGED V1

p(self) ==
  \/ ncs(self)
  \/ e1(self)
  \/ e2(self)
  \/ e3(self)
  \/ e4(self)
  \/ w1(self)
  \/ w2(self)
  \/ cs(self)
  \/ exit(self)

Next == \E self \in Procs : p(self)

Spec ==
  /\ Init
  /\ [][Next]_vars
  /\ \A self \in Procs : WF_vars((V3[self] # "ncs") /\ p(self))

O1 == V2 \in [Procs -> TicketValues]

O2 == V5 \in [Procs -> TicketValues]

TypeOK ==
  /\ V3 \in [Procs -> ControlStates]
  /\ V1 \in [Procs -> BOOLEAN]
  /\ O2
  /\ V7 \in [Procs -> Procs]
  /\ O1
  /\ V4 \in [Procs -> ProcSet]
  /\ V6 \in [Procs -> PreviousValues]

MutualExclusion ==
  \A i, j \in Procs : (V3[i] = "cs" /\ V3[j] = "cs") => (i = j)

IInv == MutualExclusion

Inv == TypeOK /\ IInv

Trying(i) == V3[i] \in {"e1", "e2", "e3", "e3w", "e4", "w1", "w2"}

DeadlockFree ==
  (\E self \in Procs : Trying(self)) ~> (\E self \in Procs : V3[self] = "cs")

StarvationFree ==
  \A self \in Procs : Trying(self) ~> (V3[self] = "cs")

=============================================================================
