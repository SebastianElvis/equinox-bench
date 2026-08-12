------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets

CONSTANTS N, MaxNat

VARIABLES V3, V1, V5, V7, V2, V4, V6

vars == <<V3, V1, V5, V7, V2, V4, V6>>

\* The configuration uses this finite set for intermediate safe writes.
NatOverride == 0..MaxNat

CheckerTickets == 0..MaxNat

Procs == 1..N
ProcSet == SUBSET Procs

Locations == {"ncs", "e1", "e2", "e3", "e4", "w1", "w2", "cs", "exit"}

MaxOf(values) ==
  CHOOSE candidate \in values :
    \A value \in values : value <= candidate

TicketMax ==
  IF Procs = {}
  THEN 0
  ELSE MaxOf({V5[proc] : proc \in Procs})

Init ==
  /\ V3 = [proc \in Procs |-> "ncs"]
  /\ V1 = [proc \in Procs |-> FALSE]
  /\ V5 = [proc \in Procs |-> 0]
  /\ V7 = [proc \in Procs |-> {}]
  /\ V2 = [proc \in Procs |-> 0]
  /\ V4 = [proc \in Procs |-> -1]
  /\ V6 = [proc \in Procs |-> -1]

ncs(self) ==
  /\ self \in Procs
  /\ V3[self] = "ncs"
  /\ V3' = [V3 EXCEPT ![self] = "e1"]
  /\ UNCHANGED <<V1, V5, V7, V2, V4, V6>>

e1(self) ==
  /\ self \in Procs
  /\ V3[self] = "e1"
  /\ V3' = [V3 EXCEPT ![self] = "e2"]
  /\ V1' = [V1 EXCEPT ![self] = TRUE]
  /\ UNCHANGED <<V5, V7, V2, V4, V6>>

e2(self) ==
  /\ self \in Procs
  /\ V3[self] = "e2"
  /\ V3' = [V3 EXCEPT ![self] = "e3"]
  /\ V2' = [V2 EXCEPT ![self] = TicketMax]
  /\ UNCHANGED <<V1, V5, V7, V4, V6>>

e3(self) ==
  /\ self \in Procs
  /\ V3[self] = "e3"
  /\ \/ \E ticket \in Nat :
          /\ V5' = [V5 EXCEPT ![self] = ticket]
          /\ UNCHANGED <<V3, V1, V7, V2, V4, V6>>
     \/ /\ V5' = [V5 EXCEPT ![self] = V2[self] + 1]
        /\ V3' = [V3 EXCEPT ![self] = "e4"]
        /\ UNCHANGED <<V1, V7, V2, V4, V6>>

e4(self) ==
  /\ self \in Procs
  /\ V3[self] = "e4"
  /\ V3' = [V3 EXCEPT ![self] = "w1"]
  /\ V1' = [V1 EXCEPT ![self] = FALSE]
  /\ V7' = [V7 EXCEPT ![self] =
        IF V5[self] = 1
        THEN {proc \in Procs : proc < self}
        ELSE Procs \ {self}]
  /\ UNCHANGED <<V5, V2, V4, V6>>

w1(self) ==
  /\ self \in Procs
  /\ V3[self] = "w1"
  /\ \/ /\ V7[self] = {}
        /\ V3' = [V3 EXCEPT ![self] = "cs"]
        /\ UNCHANGED <<V1, V5, V7, V2, V4, V6>>
     \/ \E peer \in V7[self] :
          /\ V1[peer] = FALSE
          /\ V3' = [V3 EXCEPT ![self] = "w2"]
          /\ V4' = [V4 EXCEPT ![self] = peer]
          /\ V6' = [V6 EXCEPT ![self] = -1]
          /\ UNCHANGED <<V1, V5, V7, V2>>

Before(i, j) ==
  \/ V5[i] < V5[j]
  \/ /\ V5[i] = V5[j]
     /\ i < j

Dismiss(self) ==
  \/ V5[V4[self]] = 0
  \/ Before(self, V4[self])
  \/ /\ V6[self] # -1
     /\ V6[self] # V5[V4[self]]

w2(self) ==
  /\ self \in Procs
  /\ V3[self] = "w2"
  /\ V4[self] \in V7[self]
  /\ \/ /\ Dismiss(self)
        /\ V3' = [V3 EXCEPT ![self] = "w1"]
        /\ V7' = [V7 EXCEPT ![self] = V7[self] \ {V4[self]}]
        /\ UNCHANGED <<V1, V5, V2, V4, V6>>
     \/ /\ ~Dismiss(self)
        /\ V3' = V3
        /\ V6' = [V6 EXCEPT ![self] = V5[V4[self]]]
        /\ UNCHANGED <<V1, V5, V7, V2, V4>>

cs(self) ==
  /\ self \in Procs
  /\ V3[self] = "cs"
  /\ V3' = [V3 EXCEPT ![self] = "exit"]
  /\ UNCHANGED <<V1, V5, V7, V2, V4, V6>>

exit(self) ==
  /\ self \in Procs
  /\ V3[self] = "exit"
  /\ \/ \E ticket \in Nat :
          /\ V5' = [V5 EXCEPT ![self] = ticket]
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
       WF_vars((V3[self] # "ncs") /\ p(self))

TypeOK ==
  /\ V3 \in [Procs -> Locations]
  /\ V1 \in [Procs -> BOOLEAN]
  /\ V5 \in [Procs -> CheckerTickets]
  /\ V7 \in [Procs -> ProcSet]
  /\ V2 \in [Procs -> CheckerTickets]
  /\ V4 \in [Procs -> (Procs \cup {-1})]
  /\ V6 \in [Procs -> ({-1} \cup CheckerTickets)]

MutualExclusion ==
  \A first \in Procs :
    \A second \in Procs :
      /\ first # second
      /\ V3[first] = "cs"
      => V3[second] # "cs"

IInv ==
  /\ \A self \in Procs :
       V3[self] \in {"e2", "e3", "e4"} => V1[self]
  /\ \A self \in Procs :
       V3[self] \in {"w1", "w2", "cs", "exit"} => ~V1[self]
  /\ \A self \in Procs :
       V3[self] \in {"e4", "w1", "w2", "cs"} => V5[self] # 0
  /\ \A self \in Procs :
       V3[self] = "w2" => V4[self] \in V7[self]

Inv == TypeOK /\ IInv /\ MutualExclusion

Trying(i) == V3[i] \in {"e1", "e2", "e3", "e4", "w1", "w2"}

DeadlockFree ==
  (\E self \in Procs : Trying(self)) ~>
    (\E self \in Procs : V3[self] = "cs")

StarvationFree ==
  \A self \in Procs :
    Trying(self) ~> (V3[self] = "cs")

O1 == V5 \in [Procs -> CheckerTickets]

O2 == V5 \in [Procs -> (0..(MaxNat - 1))]

=============================================================================
