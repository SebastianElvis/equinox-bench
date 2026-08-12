---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* Ballot-based consensus voting layer.  Acceptors record votes for a      *)
(* value in a ballot; a quorum of acceptors voting the same value in a     *)
(* ballot chooses that value.  A vote is only cast when it is "safe",      *)
(* i.e. it cannot conflict with a value already chosen (or being chosen)   *)
(* in an earlier ballot.                                                   *)
(***************************************************************************)
EXTENDS Integers, FiniteSets

CONSTANT Value, Acceptor, Quorum, Ballot

ASSUME QA == \A Q \in Quorum : Q \subseteq Acceptor
ASSUME QuorumAssumption == \A Q1, Q2 \in Quorum : Q1 \cap Q2 # {}
ASSUME BallotAssumption == (Ballot \cup {-1}) \subseteq Int /\ -1 \notin Ballot

VARIABLES V2, V1

vars == <<V2, V1>>

\* O14(a, b, v): acceptor a has voted for value v in ballot b.
O14(a, b, v) == <<b, v>> \in V2[a]

\* An acceptor that has cast no vote at all in ballot b.
O3(a, b) == \A v \in Value : ~ O14(a, b, v)

\* A value v is chosen in ballot b when a whole quorum voted for it there.
ChosenAt(b, v) == \E Q \in Quorum : \A a \in Q : O14(a, b, v)

\* O1: the set of values chosen (in any ballot).
O1 == {v \in Value : \E b \in Ballot : ChosenAt(b, v)}

\* An acceptor that will never again vote in ballot c (because it has
\* already moved past it) and did not vote there either.
WontVoteAt(a, c) == /\ V1[a] > c
                     /\ O3(a, c)

\* O7(b, v): value v is safe at ballot b -- no conflicting value could
\* still become chosen in any earlier ballot.
O7(b, v) ==
  \A c \in 0 .. (b - 1) :
    \E Q \in Quorum :
      \A a \in Q : WontVoteAt(a, c) \/ O14(a, c, v)

Init == /\ V2 = [a \in Acceptor |-> {}]
        /\ V1 = [a \in Acceptor |-> -1]

IncreaseMaxBal(a, b) ==
  /\ b > V1[a]
  /\ V1' = [V1 EXCEPT ![a] = b]
  /\ V2' = V2

VoteFor(a, b, v) ==
  /\ V1[a] =< b
  /\ O3(a, b)
  /\ \A c \in Acceptor :
        \A w \in Value : O14(c, b, w) => (w = v)
  /\ O7(b, v)
  /\ V2' = [V2 EXCEPT ![a] = @ \cup {<<b, v>>}]
  /\ V1' = [V1 EXCEPT ![a] = b]

A5(self) ==
  \E b \in Ballot :
     \/ IncreaseMaxBal(self, b)
     \/ \E v \in Value : VoteFor(self, b, v)

Next == \E self \in Acceptor : A5(self)

Spec == Init /\ [][Next]_vars

\* O8: type correctness -- the domains and ranges of both state variables.
O8 == /\ V2 \in [Acceptor -> SUBSET (Ballot \X Value)]
      /\ V1 \in [Acceptor -> Ballot \cup {-1}]

\* O10: one acceptor cannot vote for two different values in one ballot.
O10 == \A a \in Acceptor, b \in Ballot, v1, v2 \in Value :
          O14(a, b, v1) /\ O14(a, b, v2) => v1 = v2

\* O11: every cast vote was safe at its ballot.
O11 == \A a \in Acceptor, b \in Ballot, v \in Value :
          O14(a, b, v) => O7(b, v)

\* O12: two acceptors cannot vote for different values in one ballot.
O12 == \A a1, a2 \in Acceptor, b \in Ballot, v1, v2 \in Value :
          O14(a1, b, v1) /\ O14(a2, b, v2) => v1 = v2

\* O13: an acceptor casts no vote in any ballot above its highest ballot.
O13 == \A a \in Acceptor, b \in Ballot :
          b > V1[a] => O3(a, b)

\* O6: refinement to the abstract consensus specification, whose only
\* invariant is that at most one value is ever chosen.
O6 == \A v1, v2 \in O1 : v1 = v2

=============================================================================
