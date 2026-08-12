------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANT N

ASSUME N \in Nat \ {0}

Nodes == 1..N
Identities == 1..N

Candidate == "candidate"
Lost == "lost"
Won == "won"

Send == "send"
Receive == "receive"

Identity == [self \in Nodes |-> self]

O8(self) == IF self = N THEN 1 ELSE self + 1

VARIABLES V2, V3, V1, V4

vars == <<V2, V3, V1, V4>>

Init ==
    /\ V2 \in [Nodes -> BOOLEAN]
    /\ V3 = [self \in Nodes |-> IF V2[self] THEN Candidate ELSE Lost]
    /\ V1 = [self \in Nodes |-> Send]
    /\ V4 = [self \in Nodes |-> {}]

Remove(self, message) ==
    [V4 EXCEPT ![self] = @ \ {message}]

Forward(self, message) ==
    [node \in Nodes |->
        IF node = self /\ node = O8(self) THEN (V4[node] \ {message}) \cup {message}
        ELSE IF node = self THEN V4[node] \ {message}
        ELSE IF node = O8(self) THEN V4[node] \cup {message}
        ELSE V4[node]]

InitialSend(self) ==
    /\ self \in Nodes
    /\ V1[self] = Send
    /\ V1' = [V1 EXCEPT ![self] = Receive]
    /\ V4' = IF V2[self]
              THEN [V4 EXCEPT ![O8(self)] = @ \cup {Identity[self]}]
              ELSE V4
    /\ UNCHANGED <<V2, V3>>

A1 == \E self \in Nodes : InitialSend(self)

A2(self) ==
    \E message \in V4[self] :
        /\ self \in Nodes
        /\ V1[self] = Receive
        /\ V3[self] = Lost
        /\ V4' = Forward(self, message)
        /\ UNCHANGED <<V2, V3, V1>>

A3(self) ==
    \E message \in V4[self] :
        /\ self \in Nodes
        /\ V1[self] = Receive
        /\ V3[self] = Candidate
        /\ message # Identity[self]
        /\ IF message < Identity[self]
              THEN /\ V3' = [V3 EXCEPT ![self] = Lost]
                   /\ V4' = Forward(self, message)
              ELSE /\ UNCHANGED V3
                   /\ V4' = Remove(self, message)
        /\ UNCHANGED <<V2, V1>>

A4(self) ==
    \E message \in V4[self] :
        /\ self \in Nodes
        /\ V1[self] = Receive
        /\ V3[self] = Candidate
        /\ message = Identity[self]
        /\ V3' = [V3 EXCEPT ![self] = Won]
        /\ V4' = Remove(self, message)
        /\ UNCHANGED <<V2, V1>>

Step(self) == InitialSend(self) \/ A2(self) \/ A3(self) \/ A4(self)

Next == A1 \/ \E self \in Nodes : A2(self) \/ A3(self) \/ A4(self)

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A self \in Nodes : WF_vars(Step(self))

Winner(self) == V3[self] = Won

CandidateNode(self) == V3[self] = Candidate

O1 ==
    \A self \in Nodes :
        Winner(self) =>
            /\ V2[self]
            /\ \A other \in Nodes \ {self} : V3[other] = Lost
            /\ \A initiator \in Nodes :
                   V2[initiator] => Identity[self] <= Identity[initiator]

O2 == Cardinality({self \in Nodes : Winner(self)}) <= 1

O3 ==
    (\E self \in Nodes : CandidateNode(self)) ~>
    (\E self \in Nodes : Winner(self))

O4 == \A self \in Nodes : Winner(self) => V1[self] = Receive

O5 == \A self \in Nodes : ~V2[self] => V3[self] = Lost

O6 == \A self \in Nodes : CandidateNode(self) => V2[self]

O7 ==
    /\ V2 \in [Nodes -> BOOLEAN]
    /\ V3 \in [Nodes -> {Candidate, Lost, Won}]
    /\ V1 \in [Nodes -> {Send, Receive}]
    /\ V4 \in [Nodes -> SUBSET Identities]

=============================================================================
