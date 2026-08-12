------------------------------- MODULE Probe -------------------------------
(* Scratch module: negated reachability probes.  Not part of the package. *)
EXTENDS Solution

\* Expect a violation: some process enters the critical section holding the
\* ticket 2, i.e. real contention is explored.
NoCSWithTicket2 == \A i \in Procs : ~ (V5[i] = "cs" /\ V3[i] = 2)

\* Expect a violation: a process waits at w2 having already recorded a
\* ticket value that differs from the one the peer holds now (the safe
\* register rule of the Boulangerie).
NoRereadChange ==
  \A i \in Procs : ~ /\ V5[i] = "w2"
                     /\ V6[i] # -1
                     /\ V6[i] # V3[V4[i]]

\* Expect a violation: a process holding the ticket 1 skips the peers with a
\* larger identifier and reaches its critical section.
NoTicketOneShortcut ==
  \A i \in Procs : ~ /\ V5[i] = "cs"
                     /\ V3[i] = 1
                     /\ \E j \in Procs : j > i /\ V3[j] > 0
=============================================================================
