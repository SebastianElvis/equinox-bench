------------------------------ MODULE Solution ------------------------------
EXTENDS Integers, FiniteSets

CONSTANTS Value, Acceptor, Quorum, Ballot

VARIABLES V2, V1

vars == <<V2, V1>>

\* Every two quorums have an acceptor in common.
O1 ==
    \A q1 \in Quorum :
        \A q2 \in Quorum : q1 \cap q2 # {}

\* Acceptor a has voted in ballot b.
O3(a, b) ==
    \E v \in Value : <<b, v>> \in V2[a]

\* Value v is chosen in ballot b.
O7(b, v) ==
    \E q \in Quorum :
        \A a \in q : <<b, v>> \in V2[a]

\* Acceptor a0 blocks a future vote for oldValue in oldBallot.
Blocks(a0, actor, b, oldBallot, oldValue) ==
    /\ <<oldBallot, oldValue>> \notin V2[a0]
    /\ \/ O3(a0, oldBallot)
       \/ /\ a0 = actor
          /\ b > oldBallot
       \/ V1[a0] > oldBallot

\* Value v is safe for actor a in ballot b.  No different value can still
\* collect a quorum in an earlier ballot after this vote.
O14(a, b, v) ==
    \A oldBallot \in Ballot :
        oldBallot < b =>
            \A oldValue \in Value \ {v} :
                \A q \in Quorum :
                    \E a0 \in q : Blocks(a0, a, b, oldBallot, oldValue)

Init ==
    /\ V2 = [a \in Acceptor |-> {}]
    /\ V1 = [a \in Acceptor |-> -1]

\* Raise the highest ballot for one acceptor.
A1(self, b) ==
    /\ b \in Ballot
    /\ b > V1[self]
    /\ V1' = [V1 EXCEPT ![self] = b]
    /\ UNCHANGED V2

\* Cast value v in ballot b.
A4(self, b, v) ==
    /\ b \in Ballot
    /\ v \in Value
    /\ b >= V1[self]
    /\ ~O3(self, b)
    /\ \A other \in Acceptor \ {self} :
           \A otherValue \in Value :
               <<b, otherValue>> \in V2[other] => otherValue = v
    /\ O14(self, b, v)
    /\ V2' = [V2 EXCEPT ![self] = @ \cup {<<b, v>>}]
    /\ V1' = [V1 EXCEPT ![self] = b]

\* Cast some safe vote in ballot b.
A2(self, b) ==
    \E v \in Value : A4(self, b, v)

\* All raise actions.
A3 ==
    \E self \in Acceptor :
        \E b \in Ballot : A1(self, b)

\* One acceptor either raises its ballot or casts one vote.
A5(self) ==
    \E b \in Ballot :
        \/ A1(self, b)
        \/ A2(self, b)

Next ==
    \E self \in Acceptor : A5(self)

Spec ==
    Init /\ [][Next]_vars

\* Type conditions.
O4 == V2 \in [Acceptor -> SUBSET (Ballot \X Value)]
O5 == V1 \in [Acceptor -> ({-1} \cup Ballot)]
O8 == O4 /\ O5

\* A single acceptor cannot vote for two values in one ballot.
O10 ==
    \A a \in Acceptor :
        \A b \in Ballot :
            \A v1 \in Value :
                \A v2 \in Value :
                    /\ <<b, v1>> \in V2[a]
                    /\ <<b, v2>> \in V2[a]
                    => v1 = v2

\* Every recorded vote was safe when the acceptor cast it.
O11 ==
    \A a \in Acceptor :
        \A b \in Ballot :
            \A v \in Value :
                <<b, v>> \in V2[a] => O14(a, b, v)

\* All votes in one ballot have the same value.
O12 ==
    \A a1 \in Acceptor :
        \A a2 \in Acceptor :
            \A b \in Ballot :
                \A v1 \in Value :
                    \A v2 \in Value :
                        /\ <<b, v1>> \in V2[a1]
                        /\ <<b, v2>> \in V2[a2]
                        => v1 = v2

\* A vote cannot be above an acceptor's highest ballot.
O13 ==
    \A a \in Acceptor :
        \A b \in Ballot :
            O3(a, b) => b <= V1[a]

\* Chosen values agree.  This is the abstract consensus refinement.
O6 ==
    \A b1 \in Ballot :
        \A b2 \in Ballot :
            \A v1 \in Value :
                \A v2 \in Value :
                    /\ O7(b1, v1)
                    /\ O7(b2, v2)
                    => v1 = v2

\* Additional interface operators.
O2(b, v) == O7(b, v)
O9 == O10 /\ O12 /\ O13
O15 == O8 /\ O9 /\ O11 /\ O6

=============================================================================
