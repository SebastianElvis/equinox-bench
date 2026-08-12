---- MODULE Probe ----
(* Scratch probes used while developing Solution.  Each PN below is expected
   to be VIOLATED (they are negations of scenarios that must be reachable),
   and SpecNoFair is used to confirm that O3 really depends on the weak
   fairness conditions of Spec. *)
EXTENDS Solution

\* A late zero-copy notification is still owed while the slot has already been
\* recycled and re-issued to a new occupant over a fresh connection.
P1 == ~(\E lc \in V8 : lc.gen < V4[lc.id] /\ V11[lc.id] = "Issued"
                       /\ V2 = "Established")

\* A stale notification was actually reaped (A5) while its failed zero-copy
\* owner is still in place.
P2 == ~(V8 = {} /\ \E i \in Ids : V11[i] = "Failed" /\ V7[i] = "Zc"
                                  /\ V3[i] = 1)

\* Registry capacity and issue budget can both be saturated.
P3 == ~(V5 = MaxInflight /\ V6 = MaxOps)

\* A zero-copy send can run its full two-CQE lifecycle.
P4 == ~(\E i \in Ids : V11[i] = "Completed" /\ V7[i] = "Zc" /\ V3[i] = 2
                       /\ V9[i])

\* Same state machine, no fairness at all: O3 must fail under it.
SpecNoFair == Init /\ [][Next]_O5
======================
