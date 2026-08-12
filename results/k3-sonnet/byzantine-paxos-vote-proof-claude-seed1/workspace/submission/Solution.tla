----------------------------- MODULE Solution -----------------------------
(* Ballot-based consensus voting layer: three acceptors vote for one of two
   values across bounded ballots.  This models the constrained vote layer
   of the source Byzantine Paxos proof, refining an abstract consensus
   specification. *)
EXTENDS Integers

CONSTANTS Value, Acceptor, Quorum

ASSUME QuorumAssumption ==
  /\ \A Q \in Quorum : Q \subseteq Acceptor
  /\ \A Q1, Q2 \in Quorum : Q1 \cap Q2 # {}

VARIABLES V2, V1

vars == <<V2, V1>>

\* O1 is the bounded set of ballot numbers.
O1 == 0..2

\* O14(a, b, v): acceptor a has voted for value v in ballot b.
O14(a, b, v) == <<b, v>> \in V2[a]

\* O3(a, b): acceptor a has not voted in ballot b.
O3(a, b) == \A v \in Value : ~ O14(a, b, v)

\* An acceptor cannot vote in ballot b because its highest ballot moved past
\* b without a vote there.
CannotVoteAt(a, b) ==
  /\ V1[a] > b
  /\ O3(a, b)

\* A value is chosen in ballot b when a whole quorum voted for it there.
ChosenAt(b, v) ==
  \E Q \in Quorum : \A a \in Q : O14(a, b, v)

\* No value other than v is choosable at ballot b: every acceptor in some
\* quorum either voted for v there or can no longer vote there.
NoneOtherChoosableAt(b, v) ==
  \E Q \in Quorum : \A a \in Q : O14(a, b, v) \/ CannotVoteAt(a, b)

\* O7(b, v): value v is safe at ballot b -- no conflicting value could have
\* been, or could still be, chosen in any earlier ballot.
O7(b, v) ==
  \A c \in 0..(b - 1) : NoneOtherChoosableAt(c, v)

Init ==
  /\ V2 = [a \in Acceptor |-> {}]
  /\ V1 = [a \in Acceptor |-> -1]

IncreaseHighestBallot(self, b) ==
  /\ b > V1[self]
  /\ V1' = [V1 EXCEPT ![self] = b]
  /\ V2' = V2

VoteFor(self, b, v) ==
  /\ V1[self] =< b
  /\ O3(self, b)
  /\ \A c \in Acceptor \ {self} : \A w \in Value : O14(c, b, w) => w = v
  /\ O7(b, v)
  /\ V2' = [V2 EXCEPT ![self] = @ \cup {<<b, v>>}]
  /\ V1' = [V1 EXCEPT ![self] = b]

A5(self) ==
  \E b \in O1 :
    \/ IncreaseHighestBallot(self, b)
    \/ \E v \in Value : VoteFor(self, b, v)

Next == \E self \in Acceptor : A5(self)

Spec == Init /\ [][Next]_vars

\* O8: the domains of both state variables.
O8 ==
  /\ V2 \in [Acceptor -> SUBSET (O1 \X Value)]
  /\ V1 \in [Acceptor -> O1 \cup {-1}]

\* O10: one acceptor cannot vote for two values in one ballot.
O10 ==
  \A a \in Acceptor, b \in O1, v1, v2 \in Value :
    (O14(a, b, v1) /\ O14(a, b, v2)) => v1 = v2

\* O11: every vote is safe at its ballot.
O11 ==
  \A a \in Acceptor, b \in O1, v \in Value : O14(a, b, v) => O7(b, v)

\* O12: two acceptors cannot vote for different values in one ballot.
O12 ==
  \A a1, a2 \in Acceptor, b \in O1, v1, v2 \in Value :
    (O14(a1, b, v1) /\ O14(a2, b, v2)) => v1 = v2

\* O13: an acceptor's highest ballot bounds the ballots in which it voted.
O13 ==
  \A a \in Acceptor, b \in O1 : b > V1[a] => O3(a, b)

\* The set of values chosen by some quorum in some ballot.
chosen == {v \in Value : \E b \in O1 : ChosenAt(b, v)}

C == INSTANCE Consensus WITH chosen <- chosen

\* O6: refinement to the source abstract consensus specification.
O6 == C!Spec

=============================================================================
