------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Integers, FiniteSets

CONSTANTS N, MaxNat

\* V3 is the control state.  V1 is choosing.  V5 is the ticket.
\* V7 is the set of peers still to check.  V2 is the local maximum.
\* V4 is the selected peer.  V6 is the previous ticket read.
VARIABLES V3, V1, V5, V7, V2, V4, V6, V8

vars == <<V3, V1, V5, V7, V2, V4, V6, V8>>

Procs == 1..N
ProcSet == SUBSET Procs

PcSet == {"ncs", "e1", "e2", "e3", "e4", "w1", "w2", "cs", "exit"}

\* TLC keeps one boundary value.  O2 removes that value from the state graph.
NatOverride == 0..(MaxNat + 1)

\* A TRUE value means that the current write can expose an intermediate value.
Writing == [Procs -> BOOLEAN]

MaxTicket ==
    IF Procs = {}
    THEN 0
    ELSE CHOOSE value \in {V5[i] : i \in Procs} :
             \A peer \in Procs : V5[peer] <= value

WaitSet(self) ==
    IF V5[self] = 1
    THEN {peer \in Procs : peer < self}
    ELSE Procs \ {self}

Before(i, j) ==
    \/ V5[i] < V5[j]
    \/ /\ V5[i] = V5[j]
       /\ i < j

Init ==
    /\ V3 = [self \in Procs |-> "ncs"]
    /\ V1 = [self \in Procs |-> FALSE]
    /\ V5 = [self \in Procs |-> 0]
    /\ V7 = [self \in Procs |-> {}]
    /\ V2 = [self \in Procs |-> 0]
    /\ V4 = [self \in Procs |-> - 1]
    /\ V6 = [self \in Procs |-> - 1]
    /\ V8 = [self \in Procs |-> FALSE]

\* Leave the noncritical control.
ncs(self) ==
    /\ V3[self] = "ncs"
    /\ V3' = [V3 EXCEPT ![self] = "e1"]
    /\ UNCHANGED <<V1, V5, V7, V2, V4, V6, V8>>

\* Set the choosing flag before a ticket is selected.
e1(self) ==
    /\ V3[self] = "e1"
    /\ V3' = [V3 EXCEPT ![self] = "e2"]
    /\ V1' = [V1 EXCEPT ![self] = TRUE]
    /\ UNCHANGED <<V5, V7, V2, V4, V6, V8>>

\* Read the current ticket values and save their maximum.
e2(self) ==
    /\ V3[self] = "e2"
    /\ V3' = [V3 EXCEPT ![self] = "e3"]
    /\ V2' = [V2 EXCEPT ![self] = MaxTicket]
    /\ V8' = [V8 EXCEPT ![self] = TRUE]
    /\ UNCHANGED <<V1, V5, V7, V4, V6>>

\* This action can expose one arbitrary intermediate ticket value.
\* This action can settle the ticket at the selected value.
e3(self) ==
    /\ V3[self] = "e3"
    /\ \/ /\ V8[self]
          /\ \E value \in Nat :
                /\ V5' = [V5 EXCEPT ![self] = value]
                /\ V8' = [V8 EXCEPT ![self] = FALSE]
                /\ UNCHANGED <<V3, V1, V7, V2, V4, V6>>
       \/ /\ V3' = [V3 EXCEPT ![self] = "e4"]
          /\ V5' = [V5 EXCEPT ![self] = V2[self] + 1]
          /\ V8' = [V8 EXCEPT ![self] = FALSE]
          /\ UNCHANGED <<V1, V7, V2, V4, V6>>

\* Finish entry and select the peers that need checking.
e4(self) ==
    /\ V3[self] = "e4"
    /\ V1' = [V1 EXCEPT ![self] = FALSE]
    /\ V7' = [V7 EXCEPT ![self] = WaitSet(self)]
    /\ V3' = [V3 EXCEPT ![self] =
                    IF WaitSet(self) = {} THEN "cs" ELSE "w1"]
    /\ UNCHANGED <<V5, V2, V4, V6, V8>>

\* Select a peer only after its choosing flag is clear.
w1(self) ==
    /\ V3[self] = "w1"
    /\ \E peer \in V7[self] :
          /\ V1[peer] = FALSE
          /\ V3' = [V3 EXCEPT ![self] = "w2"]
          /\ V4' = [V4 EXCEPT ![self] = peer]
          /\ V6' = [V6 EXCEPT ![self] = - 1]
          /\ UNCHANGED <<V1, V5, V7, V2, V8>>

\* Dismiss a peer after a zero read, own priority, or a changed reread.
w2(self) ==
    /\ V3[self] = "w2"
    /\ V4[self] \in V7[self]
    /\ \/ /\ V5[V4[self]] = 0
          /\ V7' = [V7 EXCEPT ![self] = V7[self] \ {V4[self]}]
          /\ V3' = [V3 EXCEPT ![self] =
                        IF V7[self] \ {V4[self]} = {} THEN "cs" ELSE "w1"]
          /\ UNCHANGED <<V1, V5, V2, V4, V6, V8>>
       \/ /\ Before(self, V4[self])
          /\ V7' = [V7 EXCEPT ![self] = V7[self] \ {V4[self]}]
          /\ V3' = [V3 EXCEPT ![self] =
                        IF V7[self] \ {V4[self]} = {} THEN "cs" ELSE "w1"]
          /\ UNCHANGED <<V1, V5, V2, V4, V6, V8>>
       \/ /\ V6[self] # - 1
          /\ V6[self] # V5[V4[self]]
          /\ V7' = [V7 EXCEPT ![self] = V7[self] \ {V4[self]}]
          /\ V3' = [V3 EXCEPT ![self] =
                        IF V7[self] \ {V4[self]} = {} THEN "cs" ELSE "w1"]
          /\ UNCHANGED <<V1, V5, V2, V4, V6, V8>>
       \/ /\ V5[V4[self]] # 0
          /\ ~Before(self, V4[self])
          /\ (V6[self] = - 1 \/ V6[self] = V5[V4[self]])
          /\ V6' = [V6 EXCEPT ![self] = V5[V4[self]]]
          /\ UNCHANGED <<V3, V1, V5, V7, V2, V4, V8>>

\* Leave the critical control and start the zero-ticket write.
cs(self) ==
    /\ V3[self] = "cs"
    /\ V3' = [V3 EXCEPT ![self] = "exit"]
    /\ V8' = [V8 EXCEPT ![self] = TRUE]
    /\ UNCHANGED <<V1, V5, V7, V2, V4, V6>>

\* This action can expose one arbitrary exit value before it settles at zero.
exit(self) ==
    /\ V3[self] = "exit"
    /\ \/ /\ V8[self]
          /\ \E value \in Nat :
                /\ V5' = [V5 EXCEPT ![self] = value]
                /\ V8' = [V8 EXCEPT ![self] = FALSE]
                /\ UNCHANGED <<V3, V1, V7, V2, V4, V6>>
       \/ /\ V3' = [V3 EXCEPT ![self] = "ncs"]
          /\ V5' = [V5 EXCEPT ![self] = 0]
          /\ V8' = [V8 EXCEPT ![self] = FALSE]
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
    /\ \A self \in Procs : WF_vars((V3[self] # "ncs") /\ p(self))

TypeOK ==
    /\ V3 \in [Procs -> PcSet]
    /\ V1 \in [Procs -> BOOLEAN]
    /\ V5 \in [Procs -> Nat]
    /\ V7 \in [Procs -> ProcSet]
    /\ V2 \in [Procs -> Nat]
    /\ V4 \in [Procs -> ({- 1} \cup Procs)]
    /\ V6 \in [Procs -> ({- 1} \cup Nat)]
    /\ V8 \in Writing

MutualExclusion ==
    \A i, j \in Procs :
        i # j => ~(V3[i] = "cs" /\ V3[j] = "cs")

\* The selected peer stays in the work set while its ticket is reread.
IInv ==
    /\ TypeOK
    /\ \A self \in Procs :
          V3[self] = "w2" => V4[self] \in V7[self]

Inv == TypeOK /\ IInv /\ MutualExclusion

Trying(i) == V3[i] \in {"e1", "e2", "e3", "e4", "w1", "w2"}

DeadlockFree ==
    (\E i \in Procs : Trying(i)) ~> (\E i \in Procs : V3[i] = "cs")

StarvationFree ==
    \A i \in Procs : Trying(i) ~> (V3[i] = "cs")

\* O1 bounds the local maximum.  O2 is the TLC ticket bound.
O1 == \A self \in Procs : V2[self] <= MaxNat

O2 == \A self \in Procs : V5[self] <= MaxNat

=============================================================================
