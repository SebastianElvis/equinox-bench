------------------------------ MODULE Solution ------------------------------
EXTENDS Integers, FiniteSets, TLC

CONSTANTS N, MaxNat

VARIABLES V3, V1, V5, V7, V2, V4, V6

vars == <<V3, V1, V5, V7, V2, V4, V6>>

Procs == 1..N
ProcSet == SUBSET Procs

ControlStates == {"ncs", "e1", "e2", "e3", "e4",
                  "w1", "w2", "cs", "exit"}

NatOverride == 0..MaxNat

O1 == 0..MaxNat

O2 == \A self \in Procs : V5[self] \in 0..MaxNat

View ==
    << V3,
       V1,
       V5,
       [self \in Procs |->
           IF V3[self] \in {"e2", "w1", "w2"} THEN V7[self] ELSE {}],
       [self \in Procs |->
           IF V3[self] \in {"e2", "e3"} THEN V2[self] ELSE 0],
       [self \in Procs |->
           IF V3[self] = "w2" THEN V4[self] ELSE self],
       [self \in Procs |->
           IF V3[self] = "w2" THEN V6[self] ELSE -1] >>

Init ==
    /\ V3 = [self \in Procs |-> "ncs"]
    /\ V1 = [self \in Procs |-> FALSE]
    /\ V5 = [self \in Procs |-> 0]
    /\ V7 = [self \in Procs |-> {}]
    /\ V2 = [self \in Procs |-> 0]
    /\ V4 = [self \in Procs |-> self]
    /\ V6 = [self \in Procs |-> -1]

ncs(self) ==
    /\ V3[self] = "ncs"
    /\ V3' = [V3 EXCEPT ![self] = "e1"]
    /\ UNCHANGED <<V1, V5, V7, V2, V4, V6>>

e1(self) ==
    /\ V3[self] = "e1"
    /\ V3' = [V3 EXCEPT ![self] = "e2"]
    /\ V1' = [V1 EXCEPT ![self] = TRUE]
    /\ V7' = [V7 EXCEPT ![self] = Procs]
    /\ V2' = [V2 EXCEPT ![self] = 0]
    /\ UNCHANGED <<V5, V4, V6>>

e2(self) ==
    /\ V3[self] = "e2"
    /\ IF V7[self] = {}
          THEN /\ V3' = [V3 EXCEPT ![self] = "e3"]
               /\ UNCHANGED <<V1, V5, V7, V2, V4, V6>>
          ELSE \E peer \in V7[self] :
                   /\ V7' = [V7 EXCEPT ![self] = @ \ {peer}]
                   /\ V2' = [V2 EXCEPT
                                 ![self] = IF V5[peer] > @
                                           THEN V5[peer]
                                           ELSE @]
                   /\ UNCHANGED <<V3, V1, V5, V4, V6>>

e3(self) ==
    /\ V3[self] = "e3"
    /\ \/ /\ \E value \in Nat :
                    V5' = [V5 EXCEPT ![self] = value]
          /\ UNCHANGED <<V3, V1, V7, V2, V4, V6>>
       \/ /\ V5' = [V5 EXCEPT ![self] = V2[self] + 1]
          /\ V3' = [V3 EXCEPT ![self] = "e4"]
          /\ UNCHANGED <<V1, V7, V2, V4, V6>>

e4(self) ==
    /\ V3[self] = "e4"
    /\ V3' = [V3 EXCEPT ![self] = "w1"]
    /\ V1' = [V1 EXCEPT ![self] = FALSE]
    /\ V7' = [V7 EXCEPT
                  ![self] = IF V5[self] = 1
                            THEN {peer \in Procs : peer < self}
                            ELSE Procs \ {self}]
    /\ UNCHANGED <<V5, V2, V4, V6>>

w1(self) ==
    /\ V3[self] = "w1"
    /\ IF V7[self] = {}
          THEN /\ V3' = [V3 EXCEPT ![self] = "cs"]
               /\ UNCHANGED <<V1, V5, V7, V2, V4, V6>>
          ELSE \E peer \in V7[self] :
                   /\ ~V1[peer]
                   /\ V3' = [V3 EXCEPT ![self] = "w2"]
                   /\ V4' = [V4 EXCEPT ![self] = peer]
                   /\ V6' = [V6 EXCEPT ![self] = -1]
                   /\ UNCHANGED <<V1, V5, V7, V2>>

Before(i, j) ==
    \/ V5[i] < V5[j]
    \/ /\ V5[i] = V5[j]
       /\ i < j

w2(self) ==
    LET peer == V4[self]
        observed == V5[peer]
    IN  /\ V3[self] = "w2"
        /\ IF \/ observed = 0
               \/ Before(self, peer)
               \/ /\ V6[self] # -1
                  /\ V6[self] # observed
              THEN /\ V3' = [V3 EXCEPT ![self] = "w1"]
                   /\ V7' = [V7 EXCEPT ![self] = @ \ {peer}]
                   /\ UNCHANGED <<V1, V5, V2, V4, V6>>
              ELSE /\ V6' = [V6 EXCEPT ![self] = observed]
                   /\ UNCHANGED <<V3, V1, V5, V7, V2, V4>>

cs(self) ==
    /\ V3[self] = "cs"
    /\ V3' = [V3 EXCEPT ![self] = "exit"]
    /\ UNCHANGED <<V1, V5, V7, V2, V4, V6>>

exit(self) ==
    /\ V3[self] = "exit"
    /\ \/ /\ \E value \in Nat :
                    V5' = [V5 EXCEPT ![self] = value]
          /\ UNCHANGED <<V3, V1, V7, V2, V4, V6>>
       \/ /\ V5' = [V5 EXCEPT ![self] = 0]
          /\ V3' = [V3 EXCEPT ![self] = "ncs"]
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
    /\ [][Next]_vars
    /\ \A self \in Procs :
           WF_vars(p(self) /\ V3[self] # "ncs")

TypeOK ==
    /\ N \in Int
    /\ N > 0
    /\ MaxNat \in Int
    /\ MaxNat >= 0
    /\ V3 \in [Procs -> ControlStates]
    /\ V1 \in [Procs -> BOOLEAN]
    /\ V5 \in [Procs -> Int]
    /\ \A self \in Procs : V5[self] >= 0
    /\ V7 \in [Procs -> ProcSet]
    /\ V2 \in [Procs -> Int]
    /\ \A self \in Procs : V2[self] >= 0
    /\ V4 \in [Procs -> Procs]
    /\ V6 \in [Procs -> Int]
    /\ \A self \in Procs : V6[self] >= -1

MutualExclusion ==
    \A i, j \in Procs :
        (V3[i] = "cs" /\ V3[j] = "cs") => i = j

IInv ==
    /\ \A self \in Procs :
           V1[self] = (V3[self] \in {"e2", "e3", "e4"})
    /\ \A self \in Procs :
           V3[self] \in {"ncs", "e1", "e2"} => V5[self] = 0
    /\ \A self \in Procs :
           V3[self] \in {"e4", "w1", "w2", "cs"} => V5[self] > 0
    /\ \A self \in Procs :
           V3[self] = "w2" => V4[self] \in V7[self]
    /\ \A self \in Procs :
           V3[self] = "cs" => V7[self] = {}
    /\ \A i, j \in Procs :
           /\ i # j
           /\ V3[i] \in {"w1", "w2", "cs"}
           /\ V3[j] \in {"w1", "w2", "cs"}
           /\ j \notin V7[i]
           => Before(i, j)

Inv == TypeOK /\ IInv

Trying(i) ==
    V3[i] \in {"e1", "e2", "e3", "e4", "w1", "w2"}

DeadlockFree ==
    (\E i \in Procs : Trying(i)) ~>
    (\E i \in Procs : V3[i] = "cs")

StarvationFree ==
    \A i \in Procs : Trying(i) ~> (V3[i] = "cs")

=============================================================================
