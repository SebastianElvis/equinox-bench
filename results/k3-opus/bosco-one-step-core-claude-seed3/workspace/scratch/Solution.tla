-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Bosco: one-step asynchronous Byzantine consensus (safety core).         *)
(*                                                                         *)
(* N processes, Byzantine threshold T, exactly F modeled faulty processes. *)
(* Processes 1 .. N-F are correct, processes N-F+1 .. N are faulty.        *)
(*                                                                         *)
(* Each correct process broadcasts a vote for its own proposal, waits for  *)
(* votes of at least N-T distinct senders and then                         *)
(*   - decides v in one step when more than (N+3T)/2 senders vote v,       *)
(*   - otherwise falls back to an underlying consensus algorithm, whose    *)
(*     input is the unique value supported by more than (N-T)/2 senders,   *)
(*     or its own proposal when both values pass that lower threshold.     *)
(*                                                                         *)
(* Faulty processes have no local state: they are modeled by letting a     *)
(* receiver observe arbitrary (possibly conflicting) votes from them.      *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS N,                 \* total number of processes
          T,                 \* Byzantine threshold assumed by the algorithm
          F                  \* number of processes that are actually faulty

ASSUME /\ N \in Nat /\ T \in Nat /\ F \in Nat
       /\ N > 3 * T
       /\ 0 <= F /\ F <= T

VARIABLES V1,                \* V1[i]: control location of correct process i
          V2,                \* V2[i]: votes received by correct process i
          V3                 \* votes sent by the correct processes

vars == << V1, V2, V3 >>

(* Readable names for the observable variables. *)
pc   == V1
rcvd == V2
sent == V3

Proc   == 1 .. N
Corr   == 1 .. N - F
Faulty == N - F + 1 .. N

Values == {0, 1}             \* a vote carries zero or one

(* A vote is a pair << sender, value >>. *)
Vote == Proc \X Values

(***************************************************************************)
(* Control locations:                                                      *)
(*   "V0"/"V1" : proposed 0/1, nothing broadcast yet                       *)
(*   "S0"/"S1" : broadcast a vote for 0/1, waiting                         *)
(*   "D0"/"D1" : decided 0/1 in one step                                   *)
(*   "U0"/"U1" : called the underlying consensus with input 0/1            *)
(***************************************************************************)
Location == {"V0", "V1", "S0", "S1", "D0", "D1", "U0", "U1"}

-----------------------------------------------------------------------------
(* Thresholds count distinct senders. *)
Senders(msgs) == { m[1] : m \in msgs }

Support(msgs, v) == Cardinality({ m[1] : m \in { d \in msgs : d[2] = v } })

HeardEnough(msgs) == Cardinality(Senders(msgs)) >= N - T

OneStepThreshold(msgs, v) == Support(msgs, v) > (N + 3 * T) \div 2

LowThreshold(msgs, v) == Support(msgs, v) > (N - T) \div 2

(* A one-step decision has priority over any underlying-consensus step. *)
NoOneStep(msgs) == /\ ~ OneStepThreshold(msgs, 0)
                   /\ ~ OneStepThreshold(msgs, 1)

-----------------------------------------------------------------------------
TypeOK ==
  /\ pc \in [Corr -> Location]
  /\ rcvd \in [Corr -> SUBSET Vote]
  /\ sent \subseteq (Corr \X Values)

Init ==
  /\ pc \in [Corr -> {"V0", "V1"}]     \* every correct process proposes 0 or 1
  /\ rcvd = [i \in Corr |-> {}]
  /\ sent = {}

-----------------------------------------------------------------------------
(***************************************************************************)
(* Reception: the observations of the receiver are replaced by an          *)
(* arbitrary superset of them that is consistent with what the correct     *)
(* processes have sent; a faulty sender may contribute both values.        *)
(***************************************************************************)
Receive(self) ==
  \E newRcvd \in SUBSET (sent \cup (Faulty \X Values)) :
     /\ rcvd[self] \subseteq newRcvd
     /\ rcvd' = [rcvd EXCEPT ![self] = newRcvd]

(* A proposer broadcasts its value and enters the corresponding sent state. *)
UponV0(self) ==
  /\ pc[self] = "V0"
  /\ pc' = [pc EXCEPT ![self] = "S0"]
  /\ sent' = sent \cup {<< self, 0 >>}

UponV1(self) ==
  /\ pc[self] = "V1"
  /\ pc' = [pc EXCEPT ![self] = "S1"]
  /\ sent' = sent \cup {<< self, 1 >>}

(* One-step decision. *)
UponOneStep0(self) ==
  /\ pc[self] \in {"S0", "S1"}
  /\ HeardEnough(rcvd'[self])
  /\ OneStepThreshold(rcvd'[self], 0)
  /\ pc' = [pc EXCEPT ![self] = "D0"]
  /\ UNCHANGED sent

UponOneStep1(self) ==
  /\ pc[self] \in {"S0", "S1"}
  /\ HeardEnough(rcvd'[self])
  /\ OneStepThreshold(rcvd'[self], 1)
  /\ pc' = [pc EXCEPT ![self] = "D1"]
  /\ UNCHANGED sent

(* Exactly one value passes the lower threshold: adopt it. *)
UponUnderlying0(self) ==
  /\ pc[self] \in {"S0", "S1"}
  /\ HeardEnough(rcvd'[self])
  /\ NoOneStep(rcvd'[self])
  /\ LowThreshold(rcvd'[self], 0)
  /\ ~ LowThreshold(rcvd'[self], 1)
  /\ pc' = [pc EXCEPT ![self] = "U0"]
  /\ UNCHANGED sent

UponUnderlying1(self) ==
  /\ pc[self] \in {"S0", "S1"}
  /\ HeardEnough(rcvd'[self])
  /\ NoOneStep(rcvd'[self])
  /\ LowThreshold(rcvd'[self], 1)
  /\ ~ LowThreshold(rcvd'[self], 0)
  /\ pc' = [pc EXCEPT ![self] = "U1"]
  /\ UNCHANGED sent

(* Both values pass the lower threshold: keep the own proposal. *)
UponUnderlyingUndecided(self) ==
  /\ pc[self] \in {"S0", "S1"}
  /\ HeardEnough(rcvd'[self])
  /\ NoOneStep(rcvd'[self])
  /\ LowThreshold(rcvd'[self], 0)
  /\ LowThreshold(rcvd'[self], 1)
  /\ pc' = [pc EXCEPT ![self] = IF pc[self] = "S0" THEN "U0" ELSE "U1"]
  /\ UNCHANGED sent

(***************************************************************************)
(* A step of a correct process: receive, and then either perform one local *)
(* transition or make receive-only progress.                               *)
(***************************************************************************)
Step(self) ==
  /\ Receive(self)
  /\ \/ UponV0(self)
     \/ UponV1(self)
     \/ UponOneStep0(self)
     \/ UponOneStep1(self)
     \/ UponUnderlying0(self)
     \/ UponUnderlying1(self)
     \/ UponUnderlyingUndecided(self)
     \/ UNCHANGED << pc, sent >>

Next == \E self \in Corr : Step(self)

(* No fairness: this is a safety-focused finite model. *)
Spec == Init /\ [][Next]_vars

-----------------------------------------------------------------------------
(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)

(* Agreement of the one-step decisions. *)
Lemma3_0 == (\E i \in Corr : pc[i] = "D0") => (\A j \in Corr : pc[j] # "D1")
Lemma3_1 == (\E i \in Corr : pc[i] = "D1") => (\A j \in Corr : pc[j] # "D0")

(* A one-step decision agrees with every input of the underlying consensus. *)
Lemma4_0 == (\E i \in Corr : pc[i] = "D0") => (\A j \in Corr : pc[j] # "U1")
Lemma4_1 == (\E i \in Corr : pc[i] = "D1") => (\A j \in Corr : pc[j] # "U0")

(***************************************************************************)
(* Unanimity: a correct process proposed v # w exactly when it either      *)
(* still sits in location "Vw" or has sent a vote for w.  Hence the         *)
(* antecedents below characterize the runs with a unanimous input.         *)
(***************************************************************************)
Unanimous(v) ==
  /\ \A i \in Corr : pc[i] # (IF v = 0 THEN "V1" ELSE "V0")
  /\ \A m \in sent : m[2] = v

(* Under a unanimous input, no correct process decides the opposite value  *)
(* nor calls the underlying consensus with it.                             *)
OneStep0 == Unanimous(0) => (\A i \in Corr : pc[i] \notin {"D1", "U1"})
OneStep1 == Unanimous(1) => (\A i \in Corr : pc[i] \notin {"D0", "U0"})

=============================================================================
