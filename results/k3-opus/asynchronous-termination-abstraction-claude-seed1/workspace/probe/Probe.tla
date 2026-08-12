---------------------------------- MODULE Probe ----------------------------------
\* Scratch probe: checks that O1 is inductive (bounded version of the type
\* invariant so that TLC can enumerate the initial states).
EXTENDS Solution

IInit ==
    /\ V1 \in [O4 -> BOOLEAN]
    /\ V2 \in [O4 -> 0 .. 2]
    /\ V3 \in BOOLEAN
    /\ (V3 => O12)

ISpec == IInit /\ [][Next]_vars

\* Sanity probes: these must FAIL, showing the model really can do things.
NeverDetected == ~ V3
NeverTwoPending == \A n \in O4 : V2[n] < 2
==================================================================================
