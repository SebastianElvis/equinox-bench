------------------------------ MODULE Solution ------------------------------
EXTENDS Integers, FiniteSets

CONSTANTS N, MaxNat

Procs == 1..N
ProcSet == SUBSET Procs

VARIABLES V3, V1, V5, V7, V2, V4, V6

O1 == <<V3, V1, V5, V7, V2, V4, V6>>

NatOverride == 0..MaxNat

Init ==
    /\ V3 = [self \in Procs |-> FALSE]
    /\ V1 = [self \in Procs |-> "ncs"]
    /\ V5 = [self \in Procs |-> {}]
    /\ V7 = [self \in Procs |-> 1]
    /\ V2 = [self \in Procs |-> 0]
    /\ V4 = [self \in Procs |-> 0]
    /\ V6 = [self \in Procs |-> -1]

ncs(self) ==
    /\ V1[self] = "ncs"
    /\ V1' = [V1 EXCEPT ![self] = "e1"]
    /\ UNCHANGED <<V3, V5, V7, V2, V4, V6>>

e1(self) ==
    /\ V1[self] = "e1"
    /\ V3' = [V3 EXCEPT ![self] = TRUE]
    /\ V1' = [V1 EXCEPT ![self] = "e2"]
    /\ V7' = [V7 EXCEPT ![self] = 1]
    /\ V2' = [V2 EXCEPT ![self] = 0]
    /\ UNCHANGED <<V5, V4, V6>>

e2(self) ==
    /\ V1[self] = "e2"
    /\ V2' = [V2 EXCEPT ![self] =
                    IF @ < V4[V7[self]] THEN V4[V7[self]] ELSE @]
    /\ V7' = [V7 EXCEPT ![self] =
                    IF @ = N THEN @ ELSE @ + 1]
    /\ V1' = [V1 EXCEPT ![self] =
                    IF V7[self] = N THEN "e3" ELSE @]
    /\ UNCHANGED <<V3, V5, V4, V6>>

e3(self) ==
    /\ V1[self] = "e3"
    /\ \E value \in Nat :
           /\ V4' = [V4 EXCEPT ![self] = value]
           /\ IF value = V2[self] + 1
                 THEN V1' = [V1 EXCEPT ![self] = "e4"]
                 ELSE V1' = V1
    /\ UNCHANGED <<V3, V5, V7, V2, V6>>

e4(self) ==
    /\ V1[self] = "e4"
    /\ V3' = [V3 EXCEPT ![self] = FALSE]
    /\ V1' = [V1 EXCEPT ![self] = "w1"]
    /\ V5' = [V5 EXCEPT ![self] =
                    IF V4[self] = 1
                    THEN {peer \in Procs : peer < self}
                    ELSE Procs \ {self}]
    /\ UNCHANGED <<V7, V2, V4, V6>>

w1(self) ==
    /\ V1[self] = "w1"
    /\ IF V5[self] = {}
          THEN /\ V1' = [V1 EXCEPT ![self] = "cs"]
               /\ UNCHANGED <<V3, V5, V7, V2, V4, V6>>
          ELSE /\ \E peer \in V5[self] :
                       /\ ~V3[peer]
                       /\ V7' = [V7 EXCEPT ![self] = peer]
                       /\ V6' = [V6 EXCEPT ![self] = -1]
               /\ V1' = [V1 EXCEPT ![self] = "w2"]
               /\ UNCHANGED <<V3, V5, V2, V4>>

Before(i, j) ==
    \/ V4[i] < V4[j]
    \/ /\ V4[i] = V4[j]
       /\ i < j

w2(self) ==
    LET peer == V7[self]
        changed == /\ V6[self] # -1
                   /\ V6[self] # V4[peer]
        dismiss == \/ V4[peer] = 0
                   \/ Before(self, peer)
                   \/ changed
    IN  /\ V1[self] = "w2"
        /\ IF dismiss
              THEN /\ V5' = [V5 EXCEPT ![self] = @ \ {peer}]
                   /\ V1' = [V1 EXCEPT ![self] = "w1"]
                   /\ UNCHANGED <<V3, V7, V2, V4, V6>>
              ELSE /\ V6' = [V6 EXCEPT ![self] = V4[peer]]
                   /\ UNCHANGED <<V3, V1, V5, V7, V2, V4>>

cs(self) ==
    /\ V1[self] = "cs"
    /\ V1' = [V1 EXCEPT ![self] = "exit"]
    /\ UNCHANGED <<V3, V5, V7, V2, V4, V6>>

exit(self) ==
    /\ V1[self] = "exit"
    /\ \E value \in Nat :
           /\ V4' = [V4 EXCEPT ![self] = value]
           /\ IF value = 0
                 THEN V1' = [V1 EXCEPT ![self] = "ncs"]
                 ELSE V1' = V1
    /\ UNCHANGED <<V3, V5, V7, V2, V6>>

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
    /\ [][Next]_O1
    /\ \A self \in Procs : WF_O1(V1[self] # "ncs" /\ p(self))

TypeOK ==
    /\ V3 \in [Procs -> BOOLEAN]
    /\ V1 \in [Procs ->
                  {"ncs", "e1", "e2", "e3", "e4",
                   "w1", "w2", "cs", "exit"}]
    /\ V5 \in [Procs -> ProcSet]
    /\ V7 \in [Procs -> Procs]
    /\ V2 \in [Procs -> Nat]
    /\ V4 \in [Procs -> Nat]
    /\ V6 \in [Procs -> (Nat \cup {-1})]

MutualExclusion ==
    \A i, j \in Procs : (V1[i] = "cs" /\ V1[j] = "cs") => i = j

IInv ==
    /\ TypeOK
    /\ MutualExclusion

Inv == IInv

Trying(i) == V1[i] \in {"e1", "e2", "e3", "e4", "w1", "w2"}

DeadlockFree ==
    (\E i \in Procs : Trying(i)) ~> (\E i \in Procs : V1[i] = "cs")

StarvationFree ==
    \A i \in Procs : Trying(i) ~> V1[i] = "cs"

O2 == \A self \in Procs : V4[self] <= MaxNat

=============================================================================
