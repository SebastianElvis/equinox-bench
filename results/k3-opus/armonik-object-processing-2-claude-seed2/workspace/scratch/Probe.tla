-------------------------------- MODULE Probe --------------------------------
EXTENDS Solution

SafetySpec == Init /\ [][Next]_vars

\* Should be VIOLATED: a state with one completed, one aborted, one registered
\* object and a targeted completed object must be reachable.
NoWitness == ~ (\E x, y, z \in Object :
                   /\ x # y /\ y # z /\ x # z
                   /\ V1[x] = O6 /\ V1[y] = O5 /\ V1[z] = O9
                   /\ x \in V2)

\* Should HOLD: a targeted object is never unknown.
TargetedNotUnknown == \A x \in V2 : V1[x] # O10

\* Should HOLD: while it stays targeted, a registered object is finalized.
Progress == \A x \in Object :
              [](x \in V2 /\ V1[x] = O9 => <>(V1[x] \in {O6, O5} \/ x \notin V2))

\* Should HOLD: both outcomes remain possible for every registered object.
BothOutcomes == \A x \in Object :
                  (V1[x] = O9) => /\ ENABLED A2({x})
                                  /\ ENABLED A1({x})
==============================================================================
