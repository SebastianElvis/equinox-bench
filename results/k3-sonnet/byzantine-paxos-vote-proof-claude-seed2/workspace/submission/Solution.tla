---------------------------- MODULE Solution ----------------------------
(* Ballot-based consensus voting layer: the constrained vote layer used   *)
(* by the source Byzantine Paxos proof. Acceptors raise their highest     *)
(* ballot or cast a vote for a value in a ballot, subject to a safety     *)
(* condition that keeps every two quorums from voting for different      *)
(* values in the same ballot.                                             *)

EXTENDS Integers, FiniteSets

CONSTANTS Value, Acceptor, Quorum

ASSUME QuorumAssumption ==
  /\ \A Q \in Quorum : Q \subseteq Acceptor
  /\ \A Q1, Q2 \in Quorum : Q1 \cap Q2 # {}

VARIABLES V2, V1

vars == <<V2, V1>>

\* O1: the fixed set of ballot numbers used by this model.
O1 == 0..2

\* O14(a, b, v): acceptor a has voted for value v in ballot b.
O14(a, b, v) == <<b, v>> \in V2[a]

\* O3(a, b): acceptor a can never vote in ballot b (from this state on),
\* because its highest ballot has already moved past b.
O3(a, b) == V1[a] > b

\* O7(b, v): value v has been chosen in ballot b, i.e. some quorum's
\* every member has voted for v in ballot b.
O7(b, v) == \E Q \in Quorum : \A a \in Q : O14(a, b, v)

\* IsSafeAt(b, v): earlier ballots and the acceptors' highest ballots
\* prevent a value other than v from ever becoming chosen in a ballot
\* below b.
IsSafeAt(b, v) ==
  \A c \in {x \in O1 : x < b} :
    \E Q \in Quorum :
      \A a \in Q : O14(a, c, v) \/ O3(a, c)

Init ==
  /\ V1 = [a \in Acceptor |-> -1]
  /\ V2 = [a \in Acceptor |-> {}]

A5(self) ==
  \E b \in O1 :
    \/ \* Raise self's highest ballot.
       /\ b > V1[self]
       /\ V1' = [V1 EXCEPT ![self] = b]
       /\ V2' = V2
    \/ \* Cast a vote for some value in ballot b.
       \E v \in Value :
         /\ b >= V1[self]
         /\ \A w \in Value : ~O14(self, b, w)
         /\ \A a \in Acceptor \ {self} :
              \A w \in Value : O14(a, b, w) => w = v
         /\ IsSafeAt(b, v)
         /\ V2' = [V2 EXCEPT ![self] = @ \cup {<<b, v>>}]
         /\ V1' = [V1 EXCEPT ![self] = b]

Next == \E self \in Acceptor : A5(self)

Spec == Init /\ [][Next]_vars

-----------------------------------------------------------------------------
\* Properties

\* O8: the domains and ranges of both state variables are as intended.
O8 ==
  /\ V1 \in [Acceptor -> ({-1} \cup O1)]
  /\ V2 \in [Acceptor -> SUBSET (O1 \times Value)]

\* O10: an acceptor never votes for two different values in one ballot.
O10 ==
  \A a \in Acceptor, b \in O1, v1, v2 \in Value :
    (O14(a, b, v1) /\ O14(a, b, v2)) => v1 = v2

\* O11: every cast vote was safe at the ballot in which it was cast.
O11 ==
  \A a \in Acceptor, b \in O1, v \in Value :
    O14(a, b, v) => IsSafeAt(b, v)

\* O12: two acceptors never vote for different values in the same ballot.
O12 ==
  \A a1, a2 \in Acceptor, b \in O1, v1, v2 \in Value :
    (O14(a1, b, v1) /\ O14(a2, b, v2)) => v1 = v2

\* O13: an acceptor never has a vote in a ballot above its highest ballot.
O13 ==
  \A a \in Acceptor, b \in O1 :
    (\E v \in Value : O14(a, b, v)) => b <= V1[a]

\* Refinement to the source abstract consensus specification: the set of
\* chosen values, viewed through this mapping, obeys the abstract spec.
ChosenValues == {v \in Value : \E b \in O1 : O7(b, v)}

AC == INSTANCE Consensus WITH Value <- Value, chosen <- ChosenValues

O6 == AC!Spec

=============================================================================
