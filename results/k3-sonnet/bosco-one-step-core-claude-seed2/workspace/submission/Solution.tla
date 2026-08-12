---------------------------- MODULE Solution ----------------------------
(* Bosco one-step asynchronous Byzantine consensus core.
   N processes, T Byzantine threshold, F modeled faulty processes.
   Processes 1..N-F are correct; processes N-F+1..N are faulty and have
   no local state, only arbitrary possibly-conflicting votes. *)

EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

ASSUME /\ N \in Nat /\ T \in Nat /\ F \in Nat
       /\ N > 3 * T
       /\ 0 <= F /\ F <= T

Proc    == 1 .. N
Correct == 1 .. (N - F)
Faulty  == (N - F + 1) .. N

Values == {0, 1}

(* A vote identifies a sender and carries a value. *)
Vote      == [sender: Proc,    value: Values]
CorrectVote == [sender: Correct, value: Values]

Locs == {"V0", "V1", "Sent0", "Sent1",
         "Decided0", "Decided1", "Underlying0", "Underlying1"}

VARIABLES V1, V2, V3
vars == <<V1, V2, V3>>

(* V1: control location (and immutable original proposal) per correct process
   V2: grow-only set of votes each correct process has received
   V3: global set of votes broadcast by correct processes *)

----------------------------------------------------------------------------
(* Helpers *)

Senders(S)      == {r.sender : r \in S}
VotesFor(S, v)  == {r \in S : r.value = v}
CountFor(S, v)  == Cardinality(Senders(VotesFor(S, v)))
HeardCount(S)   == Cardinality(Senders(S))

FaultyVotes == {[sender |-> f, value |-> v] : f \in Faulty, v \in Values}
MaxReceivable == V3 \cup FaultyVotes

(* Strictly more than (N - T) / 2 senders support v, expressed without
   integer-division rounding pitfalls. *)
LowSupport(self, v) == 2 * CountFor(V2[self], v) > N - T

(* One-step threshold: heard from >= N - T senders, and strictly more
   than (N + 3T) / 2 support v. *)
OneStep0(self) == /\ HeardCount(V2[self]) >= N - T
                   /\ 2 * CountFor(V2[self], 0) > N + 3 * T
OneStep1(self) == /\ HeardCount(V2[self]) >= N - T
                   /\ 2 * CountFor(V2[self], 1) > N + 3 * T

Waiting == {"Sent0", "Sent1"}
Terminal == {"Decided0", "Decided1", "Underlying0", "Underlying1"}

----------------------------------------------------------------------------
(* Initial state: each correct process independently proposes 0 or 1,
   no message sent or received. *)

Init ==
  /\ V1 \in [Correct -> {[loc |-> "V0", val |-> 0], [loc |-> "V1", val |-> 1]}]
  /\ V2 = [p \in Correct |-> {}]
  /\ V3 = {}

TypeOK ==
  /\ V1 \in [Correct -> [loc: Locs, val: Values]]
  /\ V2 \in [Correct -> SUBSET Vote]
  /\ V3 \in SUBSET CorrectVote

----------------------------------------------------------------------------
(* Actions *)

(* A proposer broadcasts its value and enters the corresponding sent state. *)
UponV0(self) ==
  /\ V1[self].loc = "V0"
  /\ LET vt == [sender |-> self, value |-> 0] IN
       /\ V3' = V3 \cup {vt}
       /\ V2' = [V2 EXCEPT ![self] = @ \cup {vt}]
  /\ V1' = [V1 EXCEPT ![self] = [@ EXCEPT !.loc = "Sent0"]]

UponV1(self) ==
  /\ V1[self].loc = "V1"
  /\ LET vt == [sender |-> self, value |-> 1] IN
       /\ V3' = V3 \cup {vt}
       /\ V2' = [V2 EXCEPT ![self] = @ \cup {vt}]
  /\ V1' = [V1 EXCEPT ![self] = [@ EXCEPT !.loc = "Sent1"]]

(* Receive: replace the receiver's observations by any superset
   consistent with correct sends and arbitrary (possibly equivocating)
   faulty votes. Correct senders never equivocate. *)
Receive(self) ==
  /\ V1[self].loc \notin Terminal
  /\ \E S \in SUBSET MaxReceivable :
       /\ V2[self] \subseteq S
       /\ S # V2[self]
       /\ V2' = [V2 EXCEPT ![self] = S]
  /\ UNCHANGED <<V1, V3>>

(* One-step decisions take priority: reaching a one-step threshold
   disables the underlying-consensus transitions below. *)
UponOneStep0(self) ==
  /\ V1[self].loc \in Waiting
  /\ OneStep0(self)
  /\ V1' = [V1 EXCEPT ![self] = [@ EXCEPT !.loc = "Decided0"]]
  /\ UNCHANGED <<V2, V3>>

UponOneStep1(self) ==
  /\ V1[self].loc \in Waiting
  /\ OneStep1(self)
  /\ V1' = [V1 EXCEPT ![self] = [@ EXCEPT !.loc = "Decided1"]]
  /\ UNCHANGED <<V2, V3>>

(* Exactly one value has more than (N-T)/2 support, and neither reaches
   the one-step threshold: invoke underlying consensus with that value. *)
UponUnderlying0(self) ==
  /\ V1[self].loc \in Waiting
  /\ LowSupport(self, 0) /\ ~LowSupport(self, 1)
  /\ ~OneStep0(self) /\ ~OneStep1(self)
  /\ V1' = [V1 EXCEPT ![self] = [@ EXCEPT !.loc = "Underlying0"]]
  /\ UNCHANGED <<V2, V3>>

UponUnderlying1(self) ==
  /\ V1[self].loc \in Waiting
  /\ LowSupport(self, 1) /\ ~LowSupport(self, 0)
  /\ ~OneStep0(self) /\ ~OneStep1(self)
  /\ V1' = [V1 EXCEPT ![self] = [@ EXCEPT !.loc = "Underlying1"]]
  /\ UNCHANGED <<V2, V3>>

(* Both values reach the lower threshold but neither reaches the
   higher one: invoke underlying consensus with the process's own
   proposal. *)
UponUnderlyingUndecided(self) ==
  /\ V1[self].loc \in Waiting
  /\ LowSupport(self, 0) /\ LowSupport(self, 1)
  /\ ~OneStep0(self) /\ ~OneStep1(self)
  /\ V1' = [V1 EXCEPT ![self] =
              [@ EXCEPT !.loc = IF V1[self].val = 0
                                 THEN "Underlying0" ELSE "Underlying1"]]
  /\ UNCHANGED <<V2, V3>>

(* A process step combines reception with one local transition, or is
   receive-only progress. *)
Step(self) ==
  \/ Receive(self)
  \/ UponV0(self)
  \/ UponV1(self)
  \/ UponOneStep0(self)
  \/ UponOneStep1(self)
  \/ UponUnderlying0(self)
  \/ UponUnderlying1(self)
  \/ UponUnderlyingUndecided(self)

Next == \E self \in Correct : Step(self)

Spec == Init /\ [][Next]_vars

----------------------------------------------------------------------------
(* Safety properties *)

(* No two correct processes decide different values. *)
Agreement ==
  ~ \E p, q \in Correct : V1[p].loc = "Decided0" /\ V1[q].loc = "Decided1"

(* If a correct process decides a value, no correct process invokes
   underlying consensus with the opposite value. *)
Lemma3_0 ==
  (\E p \in Correct : V1[p].loc = "Decided0")
    => (\A q \in Correct : V1[q].loc # "Underlying1")

Lemma3_1 ==
  (\E p \in Correct : V1[p].loc = "Decided1")
    => (\A q \in Correct : V1[q].loc # "Underlying0")

(* Under unanimous input, correct processes neither decide the
   opposite value nor invoke underlying consensus. *)
Lemma4_0 ==
  (\A p \in Correct : V1[p].val = 0)
    => (\A q \in Correct : V1[q].loc \notin {"Decided1", "Underlying0", "Underlying1"})

Lemma4_1 ==
  (\A p \in Correct : V1[p].val = 1)
    => (\A q \in Correct : V1[q].loc \notin {"Decided0", "Underlying0", "Underlying1"})

============================================================================
