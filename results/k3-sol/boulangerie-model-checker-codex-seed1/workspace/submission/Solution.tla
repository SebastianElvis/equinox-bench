------------------------------ MODULE Solution ------------------------------
EXTENDS Integers, FiniteSets

CONSTANTS N, MaxNat

VARIABLES V3, V1, V5, V7, V2, V4, V6

O1 == <<V3, V1, V5, V7, V2, V4, V6>>

Procs == 1..N
ProcSet == SUBSET Procs

NatOverride == 0..MaxNat

LOCAL Control == {"ncs", "e1", "e2", "e3", "e4",
                  "w1", "w2", "cs", "exit"}

Init ==
    /\ V3 = [self \in Procs |-> 0]
    /\ V1 = [self \in Procs |-> FALSE]
    /\ V5 = [self \in Procs |-> "ncs"]
    /\ V7 = [self \in Procs |-> {}]
    /\ V2 = [self \in Procs |-> 0]
    /\ V4 = [self \in Procs |-> self]
    /\ V6 = [self \in Procs |-> -1]

ncs(self) ==
    /\ self \in Procs
    /\ V5[self] = "ncs"
    /\ V5' = [V5 EXCEPT ![self] = "e1"]
    /\ UNCHANGED <<V3, V1, V7, V2, V4, V6>>

e1(self) ==
    /\ self \in Procs
    /\ V5[self] = "e1"
    /\ V1' = [V1 EXCEPT ![self] = TRUE]
    /\ V5' = [V5 EXCEPT ![self] = "e2"]
    /\ V7' = [V7 EXCEPT ![self] = Procs \ {self}]
    /\ V2' = [V2 EXCEPT ![self] = 0]
    /\ UNCHANGED <<V3, V4, V6>>

e2(self) ==
    /\ self \in Procs
    /\ V5[self] = "e2"
    /\ IF V7[self] = {}
          THEN /\ V5' = [V5 EXCEPT ![self] = "e3"]
               /\ UNCHANGED <<V3, V1, V7, V2, V4, V6>>
          ELSE /\ \E peer \in V7[self] :
                       /\ V7' = [V7 EXCEPT ![self] = @ \ {peer}]
                       /\ V2' = [V2 EXCEPT
                                     ![self] = IF V3[peer] > @
                                               THEN V3[peer]
                                               ELSE @]
               /\ UNCHANGED <<V3, V1, V5, V4, V6>>

e3(self) ==
    /\ self \in Procs
    /\ V5[self] = "e3"
    /\ \/ /\ \E value \in Nat :
                    V3' = [V3 EXCEPT ![self] = value]
          /\ UNCHANGED <<V1, V5, V7, V2, V4, V6>>
       \/ /\ V3' = [V3 EXCEPT ![self] = V2[self] + 1]
          /\ V5' = [V5 EXCEPT ![self] = "e4"]
          /\ UNCHANGED <<V1, V7, V2, V4, V6>>

e4(self) ==
    /\ self \in Procs
    /\ V5[self] = "e4"
    /\ V1' = [V1 EXCEPT ![self] = FALSE]
    /\ V5' = [V5 EXCEPT ![self] = "w1"]
    /\ V7' = [V7 EXCEPT
                  ![self] = IF V3[self] = 1
                            THEN {peer \in Procs : peer < self}
                            ELSE Procs \ {self}]
    /\ UNCHANGED <<V3, V2, V4, V6>>

w1(self) ==
    /\ self \in Procs
    /\ V5[self] = "w1"
    /\ IF V7[self] = {}
          THEN /\ V5' = [V5 EXCEPT ![self] = "cs"]
               /\ UNCHANGED <<V3, V1, V7, V2, V4, V6>>
          ELSE /\ \E peer \in V7[self] :
                       /\ V1[peer] = FALSE
                       /\ V4' = [V4 EXCEPT ![self] = peer]
               /\ V6' = [V6 EXCEPT ![self] = -1]
               /\ V5' = [V5 EXCEPT ![self] = "w2"]
               /\ UNCHANGED <<V3, V1, V7, V2>>

Before(i, j) ==
    \/ V3[i] < V3[j]
    \/ /\ V3[i] = V3[j]
       /\ i < j

w2(self) ==
    /\ self \in Procs
    /\ V5[self] = "w2"
    /\ LET peer == V4[self]
       IN IF \/ V3[peer] = 0
             \/ Before(self, peer)
             \/ /\ V6[self] # -1
                /\ V6[self] # V3[peer]
             THEN /\ V7' = [V7 EXCEPT ![self] = @ \ {peer}]
                  /\ V5' = [V5 EXCEPT ![self] = "w1"]
                  /\ UNCHANGED <<V3, V1, V2, V4, V6>>
             ELSE /\ V6' = [V6 EXCEPT ![self] = V3[peer]]
                  /\ UNCHANGED <<V3, V1, V5, V7, V2, V4>>

cs(self) ==
    /\ self \in Procs
    /\ V5[self] = "cs"
    /\ V5' = [V5 EXCEPT ![self] = "exit"]
    /\ UNCHANGED <<V3, V1, V7, V2, V4, V6>>

exit(self) ==
    /\ self \in Procs
    /\ V5[self] = "exit"
    /\ \/ /\ \E value \in Nat :
                    V3' = [V3 EXCEPT ![self] = value]
          /\ UNCHANGED <<V1, V5, V7, V2, V4, V6>>
       \/ /\ V3' = [V3 EXCEPT ![self] = 0]
          /\ V5' = [V5 EXCEPT ![self] = "ncs"]
          /\ UNCHANGED <<V1, V7, V2, V4, V6>>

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
    /\ \A self \in Procs :
           WF_O1((V5[self] # "ncs") /\ p(self))

TypeOK ==
    /\ V3 \in [Procs -> (Nat \cup {MaxNat + 1})]
    /\ V1 \in [Procs -> BOOLEAN]
    /\ V5 \in [Procs -> Control]
    /\ V7 \in [Procs -> ProcSet]
    /\ V2 \in [Procs -> Nat]
    /\ V4 \in [Procs -> Procs]
    /\ V6 \in [Procs -> (Nat \cup {-1})]

MutualExclusion ==
    \A i, j \in Procs :
        (V5[i] = "cs" /\ V5[j] = "cs") => i = j

IInv == MutualExclusion

Inv == TypeOK /\ IInv

Trying(i) ==
    i \in Procs /\ V5[i] \in {"e1", "e2", "e3", "e4", "w1", "w2"}

DeadlockFree ==
    (\E i \in Procs : Trying(i))
        ~> (\E i \in Procs : V5[i] = "cs")

StarvationFree ==
    \A i \in Procs : Trying(i) ~> (V5[i] = "cs")

O2 == \A self \in Procs : V3[self] <= MaxNat

=============================================================================
