------------------------------ MODULE Solution ------------------------------
EXTENDS Integers, FiniteSets

CONSTANTS Value, Acceptor, Quorum, Ballot

VARIABLES V2, V1

vars == <<V2, V1>>

O1 == Ballot

O14(a, b, v) ==
    <<b, v>> \in V2[a]

O3(a, b) ==
    /\ V1[a] > b
    /\ ~\E v \in Value : O14(a, b, v)

O7(b, v) ==
    \A c \in O1 :
        c < b =>
            \E Q \in Quorum :
                \A a \in Q : O14(a, c, v) \/ O3(a, c)

O2(b, v) ==
    \E Q \in Quorum : \A a \in Q : O14(a, b, v)

O4 ==
    {v \in Value : \E b \in O1 : O2(b, v)}

O5 ==
    O4 = {}

A3 ==
    /\ O4 = {}
    /\ \E v \in Value : O4' = {v}

O6 ==
    O5 /\ [][A3]_O4

Init ==
    /\ V2 = [a \in Acceptor |-> {}]
    /\ V1 = [a \in Acceptor |-> -1]

A1(self, b) ==
    /\ self \in Acceptor
    /\ b \in O1
    /\ b > V1[self]
    /\ V1' = [V1 EXCEPT ![self] = b]
    /\ UNCHANGED V2

A4(self, b, v) ==
    /\ self \in Acceptor
    /\ b \in O1
    /\ v \in Value
    /\ b >= V1[self]
    /\ ~\E w \in Value : O14(self, b, w)
    /\ \A other \in Acceptor \ {self} :
           \A w \in Value : O14(other, b, w) => w = v
    /\ O7(b, v)
    /\ V2' = [V2 EXCEPT ![self] = @ \cup {<<b, v>>}]
    /\ V1' = [V1 EXCEPT ![self] = b]

A2(self, b) ==
    \E v \in Value : A4(self, b, v)

A5(self) ==
    /\ self \in Acceptor
    /\ \E b \in O1 : A1(self, b) \/ A2(self, b)

Next ==
    \E self \in Acceptor : A5(self)

Spec ==
    Init /\ [][Next]_vars

O8 ==
    /\ DOMAIN V2 = Acceptor
    /\ DOMAIN V1 = Acceptor

O9 ==
    /\ V2 \in [Acceptor -> SUBSET (O1 \X Value)]
    /\ V1 \in [Acceptor -> ({-1} \cup O1)]

O10 ==
    \A a \in Acceptor :
        \A b \in O1 :
            \A v, w \in Value :
                O14(a, b, v) /\ O14(a, b, w) => v = w

O11 ==
    \A a \in Acceptor :
        \A b \in O1 :
            \A v \in Value : O14(a, b, v) => O7(b, v)

O12 ==
    \A a, other \in Acceptor :
        \A b \in O1 :
            \A v, w \in Value :
                O14(a, b, v) /\ O14(other, b, w) => v = w

O13 ==
    \A a \in Acceptor :
        \A b \in O1 :
            b > V1[a] => ~\E v \in Value : O14(a, b, v)

O15 ==
    O8 /\ O9 /\ O10 /\ O11 /\ O12 /\ O13

=============================================================================
