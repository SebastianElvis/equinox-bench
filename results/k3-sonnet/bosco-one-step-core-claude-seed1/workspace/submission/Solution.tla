------------------------------ MODULE Solution ------------------------------
(* Bosco's one-step asynchronous Byzantine consensus core.
   N processes, Byzantine threshold T, exactly F modeled faulty processes.
   Processes 1 .. N-F are correct; the rest are faulty and have no local
   state of their own -- they are represented only through arbitrary,
   possibly conflicting votes that correct processes may observe. *)

EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

ASSUME N \in Nat /\ T \in Nat /\ F \in Nat
ASSUME N > 3 * T
ASSUME 0 <= F /\ F <= T

Proc    == 1 .. N
Correct == 1 .. (N - F)
Faulty  == (N - F + 1) .. N

Values == {0, 1}

(* A vote identifies a sender and carries zero or one. *)
AllVotes == [snd : Proc, val : Values]

(* Control locations: "v0"/"v1" before broadcasting (encodes the initial
   proposal), "sentV0"/"sentV1" after broadcasting, "decided0"/"decided1"
   after a one-step decision, "under0"/"under1" after invoking underlying
   consensus (with either the single supported value or the process's own
   proposal in the tie case). *)
Locations == {"v0", "v1", "sentV0", "sentV1",
              "decided0", "decided1", "under0", "under1"}

VARIABLES V1, V2, V3
vars == <<V1, V2, V3>>

(* V1: per correct process control location.
   V2: per correct process, grow-only set of received votes.
   V3: global set of votes sent by correct processes. *)

TypeOK ==
  /\ V1 \in [Correct -> Locations]
  /\ V2 \in [Correct -> SUBSET AllVotes]
  /\ V3 \subseteq [snd : Correct, val : Values]

OneStepThreshold == (N + 3 * T) \div 2
LowThreshold      == (N - T) \div 2
HearThreshold      == N - T

HeardCount(R)      == Cardinality({p \in Proc : \E vt \in R : vt.snd = p})
SupportCount(v, R) == Cardinality({p \in Proc : \E vt \in R : vt.snd = p /\ vt.val = v})

(* R is a valid observation for self: it must extend what self has already
   seen, and any vote attributed to a correct sender must actually have
   been sent by that correct process (no correct equivocation). Votes from
   faulty senders (including equivocating pairs) are unconstrained. *)
ValidReceive(self, R) ==
  /\ V2[self] \subseteq R
  /\ R \subseteq AllVotes
  /\ \A vt \in R : vt.snd \in Correct => vt \in V3

(* The value a process originally proposed: readable from its control
   location before it broadcasts, and from the permanent record in V3
   (its own vote never changes) afterwards. *)
OrigProposal(p) ==
  IF V1[p] \in {"v0", "v1"}
  THEN IF V1[p] = "v0" THEN 0 ELSE 1
  ELSE CHOOSE v \in Values : [snd |-> p, val |-> v] \in V3

Init ==
  /\ V1 \in [Correct -> {"v0", "v1"}]
  /\ V2 = [p \in Correct |-> {}]
  /\ V3 = {}

(* Receive-only progress: the receiver's observations grow to any superset
   consistent with correct sends and arbitrary faulty votes. *)
Receive(self) ==
  /\ self \in Correct
  /\ \E R \in SUBSET AllVotes :
       /\ ValidReceive(self, R)
       /\ V2' = [V2 EXCEPT ![self] = R]
  /\ UNCHANGED <<V1, V3>>

(* A proposer broadcasts its value and enters the corresponding sent
   state, combined with a reception of the (now-updated) message set. *)
UponV0(self) ==
  /\ self \in Correct
  /\ V1[self] = "v0"
  /\ V3' = V3 \cup {[snd |-> self, val |-> 0]}
  /\ \E R \in SUBSET AllVotes :
       /\ V2[self] \subseteq R
       /\ R \subseteq AllVotes
       /\ \A w \in R : w.snd \in Correct => w \in V3'
       /\ V2' = [V2 EXCEPT ![self] = R]
  /\ V1' = [V1 EXCEPT ![self] = "sentV0"]

UponV1(self) ==
  /\ self \in Correct
  /\ V1[self] = "v1"
  /\ V3' = V3 \cup {[snd |-> self, val |-> 1]}
  /\ \E R \in SUBSET AllVotes :
       /\ V2[self] \subseteq R
       /\ R \subseteq AllVotes
       /\ \A w \in R : w.snd \in Correct => w \in V3'
       /\ V2' = [V2 EXCEPT ![self] = R]
  /\ V1' = [V1 EXCEPT ![self] = "sentV1"]

(* After hearing from at least N-T senders, decide v in one step if
   strictly more than (N+3T)/2 votes support v. *)
UponOneStep0(self) ==
  /\ self \in Correct
  /\ V1[self] \in {"sentV0", "sentV1"}
  /\ \E R \in SUBSET AllVotes :
       /\ ValidReceive(self, R)
       /\ HeardCount(R) >= HearThreshold
       /\ SupportCount(0, R) > OneStepThreshold
       /\ V2' = [V2 EXCEPT ![self] = R]
  /\ V1' = [V1 EXCEPT ![self] = "decided0"]
  /\ UNCHANGED V3

UponOneStep1(self) ==
  /\ self \in Correct
  /\ V1[self] \in {"sentV0", "sentV1"}
  /\ \E R \in SUBSET AllVotes :
       /\ ValidReceive(self, R)
       /\ HeardCount(R) >= HearThreshold
       /\ SupportCount(1, R) > OneStepThreshold
       /\ V2' = [V2 EXCEPT ![self] = R]
  /\ V1' = [V1 EXCEPT ![self] = "decided1"]
  /\ UNCHANGED V3

(* If exactly one value has strictly more than (N-T)/2 support and it does
   not reach the one-step threshold, invoke underlying consensus with that
   value. One-step decisions take priority: the one-step condition for the
   same value is explicitly excluded. *)
UponUnderlying0(self) ==
  /\ self \in Correct
  /\ V1[self] \in {"sentV0", "sentV1"}
  /\ \E R \in SUBSET AllVotes :
       /\ ValidReceive(self, R)
       /\ HeardCount(R) >= HearThreshold
       /\ SupportCount(0, R) > LowThreshold
       /\ SupportCount(1, R) <= LowThreshold
       /\ ~(SupportCount(0, R) > OneStepThreshold)
       /\ V2' = [V2 EXCEPT ![self] = R]
  /\ V1' = [V1 EXCEPT ![self] = "under0"]
  /\ UNCHANGED V3

UponUnderlying1(self) ==
  /\ self \in Correct
  /\ V1[self] \in {"sentV0", "sentV1"}
  /\ \E R \in SUBSET AllVotes :
       /\ ValidReceive(self, R)
       /\ HeardCount(R) >= HearThreshold
       /\ SupportCount(1, R) > LowThreshold
       /\ SupportCount(0, R) <= LowThreshold
       /\ ~(SupportCount(1, R) > OneStepThreshold)
       /\ V2' = [V2 EXCEPT ![self] = R]
  /\ V1' = [V1 EXCEPT ![self] = "under1"]
  /\ UNCHANGED V3

(* If both values reach the lower threshold but neither reaches the
   higher one, invoke underlying consensus with the process's own
   proposal. *)
UponUnderlyingUndecided(self) ==
  /\ self \in Correct
  /\ V1[self] \in {"sentV0", "sentV1"}
  /\ \E R \in SUBSET AllVotes :
       /\ ValidReceive(self, R)
       /\ HeardCount(R) >= HearThreshold
       /\ SupportCount(0, R) > LowThreshold
       /\ SupportCount(1, R) > LowThreshold
       /\ ~(SupportCount(0, R) > OneStepThreshold)
       /\ ~(SupportCount(1, R) > OneStepThreshold)
       /\ V2' = [V2 EXCEPT ![self] = R]
  /\ V1' = [V1 EXCEPT ![self] = IF V1[self] = "sentV0" THEN "under0" ELSE "under1"]
  /\ UNCHANGED V3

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

(* Agreement: no two correct processes decide different values. *)
Lemma3_0 ==
  (\E p \in Correct : V1[p] = "decided0") => (\A q \in Correct : V1[q] # "decided1")

Lemma3_1 ==
  (\E p \in Correct : V1[p] = "decided1") => (\A q \in Correct : V1[q] # "decided0")

(* If one correct process decides a value, no correct process invokes
   underlying consensus with the opposite value. *)
Lemma4_0 ==
  (\E p \in Correct : V1[p] = "decided0") => (\A q \in Correct : V1[q] # "under1")

Lemma4_1 ==
  (\E p \in Correct : V1[p] = "decided1") => (\A q \in Correct : V1[q] # "under0")

(* Under unanimous input v, correct processes neither decide the opposite
   value nor invoke underlying consensus with the opposite value. *)
Unanimous(v) == \A p \in Correct : OrigProposal(p) = v

OneStep0 == Unanimous(0) => (\A p \in Correct : V1[p] \notin {"decided1", "under1"})
OneStep1 == Unanimous(1) => (\A p \in Correct : V1[p] \notin {"decided0", "under0"})

===============================================================================
