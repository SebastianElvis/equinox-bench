------------------------------- MODULE Solution -------------------------------
EXTENDS Integers, FiniteSets

CONSTANTS Value, Acceptor, Quorum, Ballot

VARIABLES V2, V1

vars == <<V2, V1>>

\* A pair <<b, v>> in V2[a] means that a voted for v in ballot b.
Voted(a, b, v) == <<b, v>> \in V2[a]

\* O1 is the quorum-intersection assumption used by the vote layer.
O1 ==
  \A q1 \in Quorum : \A q2 \in Quorum : q1 \cap q2 # {}

\* O2 says that some acceptor has cast the indicated vote.
O2(b, v) == \E a \in Acceptor : Voted(a, b, v)

\* O3 says that an acceptor has not yet voted in a ballot.
O3(a, b) == \A v \in Value : ~Voted(a, b, v)

\* The high-ballot value after a possible vote by a in b.
EffectiveV1(a, b, x) ==
  IF x = a THEN
    IF V1[x] > b THEN V1[x] ELSE b
  ELSE V1[x]

\* A value w can still gain the votes of q in ballot c after a raises
\* its high ballot to b.  A previous different vote prevents new w votes.
CanSupport(a, b, x, c, w) ==
  \/ Voted(x, c, w)
  \/ /\ O3(x, c)
     /\ EffectiveV1(a, b, x) <= c

NoDifferentVote(c, w) ==
  \A x \in Acceptor : \A u \in Value \ {w} : ~Voted(x, c, u)

CanBecomeChosen(a, b, c, w) ==
  \E q \in Quorum :
    /\ \A x \in q : CanSupport(a, b, x, c, w)
    /\ (NoDifferentVote(c, w) \/ \A x \in q : Voted(x, c, w))

\* O14 says that, after a can vote in b, no earlier ballot can still
\* choose a value different from v.
O14(a, b, v) ==
  \A c \in Ballot :
    c < b =>
      \A w \in Value \ {v} : ~CanBecomeChosen(a, b, c, w)

\* O4 gives the type of the vote sets.
O4 == V2 \in [Acceptor -> SUBSET (Ballot \X Value)]

\* O5 gives the type of the high-ballot map.
O5 == V1 \in [Acceptor -> ({-1} \cup Ballot)]

\* O7 says that v is chosen in ballot b.
O7(b, v) ==
  \E q \in Quorum : \A a \in q : Voted(a, b, v)

\* O6 is the refinement relation to single-value consensus.
O6 ==
  \A b1 \in Ballot : \A b2 \in Ballot :
    \A v1 \in Value : \A v2 \in Value :
      O7(b1, v1) /\ O7(b2, v2) => v1 = v2

\* O8 checks the domains of the two state maps.
O8 == /\ DOMAIN V2 = Acceptor
      /\ DOMAIN V1 = Acceptor

O9 == O4 /\ O5

\* One acceptor cannot vote for two values in one ballot.
O10 ==
  \A a \in Acceptor : \A b \in Ballot :
    \A v \in Value : \A w \in Value :
      Voted(a, b, v) /\ Voted(a, b, w) => v = w

\* Every recorded vote remains safe at its ballot.
O11 ==
  \A a \in Acceptor : \A b \in Ballot : \A v \in Value :
    Voted(a, b, v) => O14(a, b, v)

\* All votes in one ballot have the same value.
O12 ==
  \A a1 \in Acceptor : \A a2 \in Acceptor :
    \A b \in Ballot : \A v1 \in Value : \A v2 \in Value :
      Voted(a1, b, v1) /\ Voted(a2, b, v2) => v1 = v2

\* A high ballot excludes votes by that acceptor in later ballots.
O13 ==
  \A a \in Acceptor : \A b \in Ballot :
    V1[a] < b => O3(a, b)

O15 == O8 /\ O9 /\ O10 /\ O11 /\ O12 /\ O13 /\ O6

Init ==
  /\ V2 = [a \in Acceptor |-> {}]
  /\ V1 = [a \in Acceptor |-> -1]

\* A1 raises one acceptor's high ballot and does not change votes.
A1(self, b) ==
  /\ self \in Acceptor
  /\ b \in Ballot
  /\ b > V1[self]
  /\ V1' = [V1 EXCEPT ![self] = b]
  /\ UNCHANGED V2

\* A2 is the local ballot condition for a new vote.
A2(self, b) ==
  /\ self \in Acceptor
  /\ b \in Ballot
  /\ b >= V1[self]
  /\ O3(self, b)

\* A3 is the same-ballot compatibility condition.
A3 ==
  \A a1 \in Acceptor : \A a2 \in Acceptor :
    \A b \in Ballot : \A v1 \in Value : \A v2 \in Value :
      Voted(a1, b, v1) /\ Voted(a2, b, v2) => v1 = v2

\* A4 casts one vote and raises the voter's high ballot to that ballot.
A4(self, b, v) ==
  /\ self \in Acceptor
  /\ b \in Ballot
  /\ v \in Value
  /\ A2(self, b)
  /\ \A other \in Acceptor \ {self} :
       \A w \in Value : Voted(other, b, w) => w = v
  /\ O14(self, b, v)
  /\ V2' = [V2 EXCEPT ![self] = @ \cup {<<b, v>>}]
  /\ V1' = [V1 EXCEPT ![self] = b]

\* A5 chooses either one raise or one safe vote for self.
A5(self) ==
  \E b \in Ballot :
    \/ A1(self, b)
    \/ \E v \in Value : A4(self, b, v)

Next == \E self \in Acceptor : A5(self)

Spec == Init /\ [][Next]_vars

=============================================================================
