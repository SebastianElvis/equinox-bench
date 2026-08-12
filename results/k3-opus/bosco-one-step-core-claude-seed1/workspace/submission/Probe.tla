---------------------------- MODULE Probe ----------------------------
(***************************************************************************)
(* Scratch probes used while validating Solution.  This module is not      *)
(* part of the protocol; Solution.tla does not depend on it.               *)
(*                                                                         *)
(* The "No..." predicates below are *deliberately negative*: each one says *)
(* that the corresponding local transition is never enabled together with  *)
(* a legal reception.  Checking such a predicate as an invariant of Spec   *)
(* is expected to FAIL, and the counterexample is the witness that the     *)
(* transition really is reachable in the model (action coverage).          *)
(*                                                                         *)
(* WeakOneStep is a deliberately too weak one-step threshold.  Overriding  *)
(* OneStepThreshold by it (see probe_mut.cfg) breaks Lemma3_1, which shows *)
(* that the lemmas are not vacuously true: the model really does let a     *)
(* faulty sender equivocate towards different correct receivers.           *)
(***************************************************************************)
EXTENDS Solution

NoV0    == \A i \in Corr : ~ENABLED (Receive(i) /\ UponV0(i))
NoV1    == \A i \in Corr : ~ENABLED (Receive(i) /\ UponV1(i))
NoOS0   == \A i \in Corr : ~ENABLED (Receive(i) /\ UponOneStep0(i))
NoOS1   == \A i \in Corr : ~ENABLED (Receive(i) /\ UponOneStep1(i))
NoU0    == \A i \in Corr : ~ENABLED (Receive(i) /\ UponUnderlying0(i))
NoU1    == \A i \in Corr : ~ENABLED (Receive(i) /\ UponUnderlying1(i))
NoUndec == \A i \in Corr : ~ENABLED (Receive(i) /\ UponUnderlyingUndecided(i))

WeakOneStep(msgs, v) == 2 * Support(msgs, v) > N + T
======================================================================
