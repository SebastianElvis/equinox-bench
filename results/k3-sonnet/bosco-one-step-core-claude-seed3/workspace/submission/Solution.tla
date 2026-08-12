---------------------------- MODULE Solution ----------------------------
(* Bosco: one-step asynchronous Byzantine consensus core.               *)
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

ASSUME N \in Nat /\ T \in Nat /\ F \in Nat
ASSUME N > 3 * T
ASSUME 0 <= F /\ F <= T

Procs   == 1 .. N
Correct == 1 .. (N - F)
Faulty  == (N - F + 1) .. N

(* Control locations of a correct process. `input` is the process's own
   fixed proposal, `loc` is where it currently is in the protocol. *)
Locations == {"proposed", "sent",
              "decided0", "decided1",
              "underlying0", "underlying1", "underlyingUndecided"}

(* A vote identifies a sender (any process id) and carries zero or one. *)
Vote == [sender : Procs, val : {0, 1}]

VARIABLES
  V1,   \* [Correct -> [loc : Locations, input : {0,1}]] control state
  V2,   \* [Correct -> SUBSET Vote] votes received so far, per correct process
  V3    \* SUBSET Vote, votes broadcast by correct processes so far

vars == <<V1, V2, V3>>

TypeOK ==
  /\ V1 \in [Correct -> [loc : Locations, input : {0, 1}]]
  /\ V2 \in [Correct -> SUBSET Vote]
  /\ V3 \subseteq Vote

-----------------------------------------------------------------------------
(* Helpers *)

CountSendersIn(S) == Cardinality({v.sender : v \in S})

CountValIn(S, val) == Cardinality({v.sender : v \in {x \in S : x.val = val}})

(* A vote is a valid observation: correct senders cannot equivocate, so any
   vote attributed to a correct sender must actually have been broadcast;
   faulty senders may supply either value arbitrarily. *)
ValidVote(vt) == vt.sender \in Faulty \/ vt \in V3

(* Any nondeterministic superset of the receiver's current observations that
   only adds valid votes -- models an asynchronous, non-equivocating,
   possibly-Byzantine channel. *)
ReceivableSupersets(self) ==
  {newV2 \in SUBSET Vote :
      /\ V2[self] \subseteq newV2
      /\ \A vt \in newV2 : ValidVote(vt)}

HeardEnough(S) == CountSendersIn(S) >= N - T

OneStepSupport(S, val) == 2 * CountValIn(S, val) > N + 3 * T

WeakSupport(S, val) == 2 * CountValIn(S, val) > N - T

-----------------------------------------------------------------------------
(* Global one-step-decision predicates (required, no self parameter). *)

OneStep0 == \E p \in Correct : V1[p].loc = "decided0"
OneStep1 == \E p \in Correct : V1[p].loc = "decided1"

(* If a correct process one-step decides a value, no correct process ever
   invokes underlying consensus with the opposite value. *)
Lemma3_0 == OneStep0 => (\A q \in Correct : V1[q].loc # "underlying1")
Lemma3_1 == OneStep1 => (\A q \in Correct : V1[q].loc # "underlying0")

(* Under unanimous input, correct processes neither decide the opposite
   value nor invoke underlying consensus with the opposite value. *)
Lemma4_0 ==
  (\A p \in Correct : V1[p].input = 0)
    => (\A q \in Correct : V1[q].loc \notin {"decided1", "underlying1"})
Lemma4_1 ==
  (\A p \in Correct : V1[p].input = 1)
    => (\A q \in Correct : V1[q].loc \notin {"decided0", "underlying0"})

(* No two correct processes decide different values. *)
Agreement ==
  ~ (\E p, q \in Correct : V1[p].loc = "decided0" /\ V1[q].loc = "decided1")

-----------------------------------------------------------------------------
(* Actions *)

Init ==
  /\ V1 \in [Correct -> [loc : {"proposed"}, input : {0, 1}]]
  /\ V2 = [p \in Correct |-> {}]
  /\ V3 = {}

(* Receive-only progress: grow one receiver's observed votes without taking
   any local transition. *)
Receive(self) ==
  /\ self \in Correct
  /\ V1[self].loc \in {"proposed", "sent"}
  /\ \E newV2 \in ReceivableSupersets(self) :
       V2' = [V2 EXCEPT ![self] = newV2]
  /\ UNCHANGED <<V1, V3>>

(* A proposer broadcasts its own value and enters the corresponding sent
   state. *)
UponV0(self) ==
  /\ self \in Correct
  /\ V1[self].loc = "proposed"
  /\ V1[self].input = 0
  /\ V3' = V3 \cup {[sender |-> self, val |-> 0]}
  /\ V1' = [V1 EXCEPT ![self].loc = "sent"]
  /\ UNCHANGED V2

UponV1(self) ==
  /\ self \in Correct
  /\ V1[self].loc = "proposed"
  /\ V1[self].input = 1
  /\ V3' = V3 \cup {[sender |-> self, val |-> 1]}
  /\ V1' = [V1 EXCEPT ![self].loc = "sent"]
  /\ UNCHANGED V2

(* After hearing from at least N-T senders, decide v in one step if
   strictly more than (N+3T)/2 votes support v. Combines reception with the
   local transition. *)
UponOneStep0(self) ==
  /\ self \in Correct
  /\ V1[self].loc = "sent"
  /\ \E newV2 \in ReceivableSupersets(self) :
       /\ HeardEnough(newV2)
       /\ OneStepSupport(newV2, 0)
       /\ V2' = [V2 EXCEPT ![self] = newV2]
  /\ V1' = [V1 EXCEPT ![self].loc = "decided0"]
  /\ UNCHANGED V3

UponOneStep1(self) ==
  /\ self \in Correct
  /\ V1[self].loc = "sent"
  /\ \E newV2 \in ReceivableSupersets(self) :
       /\ HeardEnough(newV2)
       /\ OneStepSupport(newV2, 1)
       /\ V2' = [V2 EXCEPT ![self] = newV2]
  /\ V1' = [V1 EXCEPT ![self].loc = "decided1"]
  /\ UNCHANGED V3

(* Exactly one value has strictly more than (N-T)/2 support and neither
   reaches the one-step threshold: invoke underlying consensus with that
   value. If both reach the lower threshold but neither reaches the higher
   one, invoke underlying consensus with the process's own proposal.
   One-step decisions take priority. *)
UponUnderlying0(self) ==
  /\ self \in Correct
  /\ V1[self].loc = "sent"
  /\ \E newV2 \in ReceivableSupersets(self) :
       /\ HeardEnough(newV2)
       /\ ~OneStepSupport(newV2, 0)
       /\ ~OneStepSupport(newV2, 1)
       /\ \/ (WeakSupport(newV2, 0) /\ ~WeakSupport(newV2, 1))
          \/ (WeakSupport(newV2, 0) /\ WeakSupport(newV2, 1)
                /\ V1[self].input = 0)
       /\ V2' = [V2 EXCEPT ![self] = newV2]
  /\ V1' = [V1 EXCEPT ![self].loc = "underlying0"]
  /\ UNCHANGED V3

UponUnderlying1(self) ==
  /\ self \in Correct
  /\ V1[self].loc = "sent"
  /\ \E newV2 \in ReceivableSupersets(self) :
       /\ HeardEnough(newV2)
       /\ ~OneStepSupport(newV2, 0)
       /\ ~OneStepSupport(newV2, 1)
       /\ \/ (WeakSupport(newV2, 1) /\ ~WeakSupport(newV2, 0))
          \/ (WeakSupport(newV2, 0) /\ WeakSupport(newV2, 1)
                /\ V1[self].input = 1)
       /\ V2' = [V2 EXCEPT ![self] = newV2]
  /\ V1' = [V1 EXCEPT ![self].loc = "underlying1"]
  /\ UNCHANGED V3

(* Neither value reaches the lower threshold: invoke underlying consensus
   without a determined value. *)
UponUnderlyingUndecided(self) ==
  /\ self \in Correct
  /\ V1[self].loc = "sent"
  /\ \E newV2 \in ReceivableSupersets(self) :
       /\ HeardEnough(newV2)
       /\ ~OneStepSupport(newV2, 0)
       /\ ~OneStepSupport(newV2, 1)
       /\ ~WeakSupport(newV2, 0)
       /\ ~WeakSupport(newV2, 1)
       /\ V2' = [V2 EXCEPT ![self] = newV2]
  /\ V1' = [V1 EXCEPT ![self].loc = "underlyingUndecided"]
  /\ UNCHANGED V3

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

=============================================================================
