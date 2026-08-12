---------------------------------- MODULE Probe ----------------------------------
EXTENDS Solution

\* The specification without the fairness condition.
SpecNoFair == Init /\ [][Next]_vars

\* Negated witness: TLC reports a counterexample iff the witness is reachable.
NotWitness ==
    ~ (\E a, b \in Object : /\ a # b
                            /\ V1[a] = O9
                            /\ a \in V2
                            /\ V1[b] = O12
                            /\ b \notin V2)
==================================================================================
