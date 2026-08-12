------------------------------ MODULE Probe ------------------------------
(* Scratch probe: checks that the refinement property O16 is not vacuous.  *)
EXTENDS Solution

(* Level 2 without the fairness condition: level 1's fairness must fail.   *)
ProbeSpecNoFairness == Init /\ [][Next]_vars

(* Targeting an unknown object: level 1's targeting action must fail.      *)
ProbeBadTarget(O) == /\ O # {}
                     /\ O \subseteq Object
                     /\ \A o \in O : V1[o] = O10
                     /\ V2' = V2 \cup O
                     /\ UNCHANGED V1

ProbeBadNext == Next \/ \E O \in SUBSET Object : ProbeBadTarget(O)

ProbeSpecBadTarget == Init /\ [][ProbeBadNext]_vars /\ O3

===========================================================================
