------------------------------ MODULE Probe ------------------------------
(***************************************************************************)
(* Scratch module used while developing Solution.  It is not part of the   *)
(* specification: ProbeOK simply re-checks the Solution invariants, while  *)
(* P1..P7 are reachability witnesses that are deliberately FALSE -- each   *)
(* one, when checked as an invariant, produces a trace demonstrating that  *)
(* the named behaviour is reachable.                                       *)
(***************************************************************************)
EXTENDS Solution

ProbeOK == TypeOK /\ O2 /\ O3

\* Deliberately violated reachability witnesses (check one as INVARIANT).
P1 == \A k \in Key : O1(k).kind # "hit"                    \* a read can hit
P2 == \A l \in LBA : V2[l] = NONE \/ V2[l].ok              \* a page can tear
P3 == ~(V5 # NONE /\ V2[V5] = NONE)                        \* dangling root
P4 == ~(V5 # NONE /\ ValidMetas = {})                      \* leaf-scan boot
P5 == ~(\E k \in Key : V1[k] # {} /\ O1(k).kind = "miss")  \* lost update
P6 == ~(\E k \in Key : O1(k).kind = "hit" /\ Cardinality(V1[k]) > 1)
P7 == ~(V5 # NONE /\ V2[V5] # NONE /\ V2[V5].ok)           \* root usable
==========================================================================
